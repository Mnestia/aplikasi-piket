from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime

from django.db import transaction
from django.db.models import Q

from personel.ketersediaan import WIB
from .arsip import baca_versi, histori_dari, pastikan_sah, simpan_versi, versi_bulan_lalu
from .data import HARI, Masukan
from .models import RevisiPetugas, Shift, VersiJadwal


def sumber_revisi(periode):
    """Lanjutkan revisi dari jalur resmi, atau draf terakhir sebelum ada pengesahan."""
    versi = list(VersiJadwal.objects.filter(periode=periode).select_related("revisi").order_by("versi"))
    resmi = next((v for v in versi if v.status == "resmi"), None)
    if not resmi:
        return versi[-1] if versi else None
    sumber = resmi
    for v in versi:
        if v.status == "draf" and hasattr(v, "revisi") and v.revisi.asal_id == sumber.pk:
            sumber = v
    return sumber


def shift_terdampak(absen):
    awal = absen.mulai.astimezone(WIB).date() - HARI
    daftar = Shift.objects.filter(Q(berlaku_pa_id=absen.personel_id) | Q(berlaku_anggota_id=absen.personel_id),
                                  tanggal__gte=awal).exclude(versi__status="arsip").select_related("versi")
    if absen.selesai:
        daftar = daftar.filter(tanggal__lte=absen.selesai.astimezone(WIB).date())
    sumber, hasil = {}, []
    for s in daftar:
        if s.versi.periode not in sumber:
            sumber[s.versi.periode] = sumber_revisi(s.versi.periode).pk
        mulai = datetime.combine(s.tanggal, s.versi.jam, WIB)
        if s.versi_id == sumber[s.versi.periode] and absen.beririsan(mulai, mulai + HARI):
            hasil.append(s)
    return hasil


@dataclass
class BulanRevisi:
    asal: VersiJadwal
    induk: VersiJadwal | None = field(init=False)

    def __post_init__(self):
        self.data, self.rencana = baca_versi(self.asal)
        self.induk = self.asal.sebelumnya
        self.kini = Masukan.saat_ini(self.data.bulan, self.data.histori)
        if self.data.jam != self.kini.jam:
            raise ValueError("Jam serah terima berubah. Susun draf bulanan dengan jam terbaru.")
        self.data.tersedia = self.kini.tersedia
        for i, orang in self.kini.orang.items():
            self.data.orang.setdefault(i, orang)["ketidakhadiran"] = orang["ketidakhadiran"]
        self.beban = Counter(i for pasangan in self.rencana.berlaku.values() for i in pasangan)

    def penugasan(self, shift, keluar):
        tanggal = shift.tanggal
        r = self.rencana
        lama = r.berlaku[tanggal]
        tersedia = self.kini.tersedia[tanggal]
        wajib = tanggal in r.kewajiban or tanggal in self.data.histori.lintas
        tetap = set(r.dasar[tanggal]) & tersedia if wajib else set()
        if keluar not in lama:
            raise ValueError("Personel yang dipilih sudah tidak bertugas pada shift tersebut.")
        if keluar in tetap:
            raise ValueError(f"{tanggal}: petugas dasar yang tersedia tetap bertugas pada Kamis wajib.")
        ganti = {keluar} | (set(lama) - tersedia)
        kursi = []
        calon = tersedia - set(lama)
        for i in lama:
            if i not in ganti:
                continue
            rekan = next(j for j in lama if j != i)
            pilihan = []
            for j in calon:
                rekan_valid = calon - {j} if rekan in ganti else {rekan}
                # Kamis wajib juga dapat mengharuskan petugas dasar yang sudah kembali.
                if any(self.kini.orang[k]["tingkat"] != self.kini.orang[j]["tingkat"]
                       and tetap <= {j, k} for k in rekan_valid):
                    pilihan.append(j)
            pilihan.sort(key=lambda j: (self.beban[j], self.kini.orang[j]["nama_personel"], j))
            kursi.append({"keluar": i, "nama": r.orang_berlaku(self.data, tanggal)[i]["nama_personel"],
                          "kunci": f"ganti_{shift.pk}_{i}", "pilihan": [
                              (j, self.kini.orang[j], self.beban[j]) for j in pilihan]})
        return {"shift": shift, "sebelum": [r.orang_berlaku(self.data, tanggal)[i] for i in lama],
                "mulai": datetime.combine(tanggal, self.data.jam, WIB),
                "selesai": datetime.combine(tanggal + HARI, self.data.jam, WIB), "kursi": kursi}

    def terapkan(self, baris, pilihan, alasan):
        d = baris["shift"].tanggal
        pasangan = list(self.rencana.berlaku[d])
        for kursi in baris["kursi"]:
            calon = pilihan.get(kursi["kunci"])
            if calon not in {str(i) for i, _, _ in kursi["pilihan"]}:
                raise ValueError(f"{d}: pilih pengganti yang tersedia untuk {kursi['nama']}.")
            pasangan[pasangan.index(kursi["keluar"])] = int(calon)
        aktual = self.kini.peran(pasangan)
        if self.kini.orang[aktual[0]]["tingkat"] == self.kini.orang[aktual[1]]["tingkat"]:
            raise ValueError(f"{d}: kedua petugas pengganti harus berbeda dan memiliki tingkat pangkat berbeda.")
        self.rencana.berlaku[d] = aktual
        self.rencana.alasan[d] = alasan
        self.rencana.snapshot_berlaku[d] = {i: self.kini.orang[i] for i in aktual}
        baris["sesudah"] = [self.kini.orang[i] for i in aktual]

    def periksa(self):
        resmi = versi_bulan_lalu(self.data.bulan).filter(status="resmi").first()
        if resmi and resmi != self.induk:
            if histori_dari(resmi) != self.data.histori:
                raise ValueError("Jadwal dasar resmi bulan sebelumnya berubah. Susun kembali draf bulanan.")
            self.induk = resmi
        self.rencana.optimal = False
        pastikan_sah(self.data, self.rencana, arsip=True)


def siapkan(shift, keluar):
    bulan, baris = {}, []
    for s in shift:
        if s.versi_id not in bulan:
            if sumber_revisi(s.versi.periode) != s.versi:
                raise ValueError("Versi sumber sudah berubah. Buka detail versi terbaru untuk melanjutkan.")
            bulan[s.versi_id] = BulanRevisi(s.versi)
        baris.append(bulan[s.versi_id].penugasan(s, keluar))
    return bulan, baris


@transaction.atomic
def simpan_revisi(bulan, alasan, akun, absen):
    hasil = []
    for b in bulan.values():
        b.periksa()
    for b in sorted(bulan.values(), key=lambda b: b.data.bulan):
        if hasil and hasil[-1].periode == (b.data.bulan - HARI).replace(day=1):
            if histori_dari(hasil[-1]) != b.data.histori:
                raise ValueError("Jadwal dasar bulan sebelumnya berbeda. Periksa kembali histori kedua bulan.")
            b.induk = hasil[-1]
        if sumber_revisi(b.data.bulan) != b.asal:
            raise ValueError("Versi sumber sudah berubah. Tinjau penggantian dari versi terbaru.")
        nomor = VersiJadwal.objects.filter(periode=b.data.bulan).latest("versi").versi + 1
        v = simpan_versi(b.data, b.rencana, nomor, b.induk, b.asal.sumber_histori, revisi=True)
        RevisiPetugas.objects.create(versi=v, asal=b.asal, pencatat=akun, nama_pencatat=akun.get_username(),
                                     alasan=alasan, absen=absen)
        hasil.append(v)
    return hasil
