from datetime import date

from django.conf import settings
from django.db import transaction

from personel.models import Personel
from .data import HARI, Histori, Masukan, Rencana, identitas
from .models import KewajibanKamis, PasanganBulanan, Shift, VersiJadwal
from .solver import susun
from .validasi import pelanggaran


def baca_versi(versi):
    orang = {int(i): nilai for i, nilai in versi.personel.items()}
    histori = Histori()
    if versi.histori:
        histori = Histori.baca(versi.histori, (versi.periode - HARI).replace(day=1), {i: i for i in orang})
    data = Masukan(versi.periode, versi.jam, orang, {
        date.fromisoformat(d): set(ids) for d, ids in versi.tersedia.items()
    }, histori)
    dasar, berlaku, alasan, snapshot = {}, {}, {}, {}
    for d, pa, ag, pa_aktif, ag_aktif, catatan, salinan in versi.shift.values_list(
        "tanggal", "dasar_pa_id", "dasar_anggota_id", "berlaku_pa_id", "berlaku_anggota_id", "alasan", "snapshot_berlaku"
    ):
        dasar[d], berlaku[d] = (pa, ag), (pa_aktif, ag_aktif)
        if catatan:
            alasan[d] = catatan
        if salinan is not None:
            snapshot[d] = {int(i): p for i, p in salinan.items()}
    wajib = {}
    for sabtu, kamis in KewajibanKamis.objects.filter(sabtu__versi=versi).values_list("sabtu__tanggal", "kamis"):
        if sabtu.weekday() != 5 or kamis != sabtu + 5 * HARI:
            raise ValueError(f"Kewajiban {kamis} memiliki tanggal asal yang salah: {sabtu}.")
        wajib[kamis] = dasar[sabtu]
    return data, Rencana(set(versi.pasangan.values_list("pa_id", "anggota_id")), dasar, berlaku, wajib, versi.optimal, alasan, snapshot)


def histori_dari(versi):
    data, rencana = baca_versi(versi)
    pastikan_sah(data, rencana, arsip=True)
    return Histori({identitas(p) for p in rencana.pasangan}, rencana.dasar, {
        d: p for d, p in rencana.kewajiban.items() if d.month != versi.periode.month
    })


def pastikan_sah(data, rencana, *, arsip=False):
    salah = pelanggaran(data, rencana, arsip=arsip)
    if salah:
        raise ValueError("Pemeriksaan jadwal gagal: " + " ".join(salah))


def versi_bulan_lalu(bulan):
    return VersiJadwal.objects.filter(periode=(bulan - HARI).replace(day=1)).order_by("-versi")


@transaction.atomic
def buat_versi(bulan, detik, *, tanpa=False, ringkasan=None, versi_baru=False, histori_draf=None, aksi=None,
               catatan_aktif=None):
    if bulan.day != 1:
        raise ValueError("Gunakan tanggal pertama sebagai identitas periode bulanan.")
    if tanpa and ringkasan is not None:
        raise ValueError("Pilih satu sumber histori awal.")
    lama = VersiJadwal.objects.filter(periode=bulan).order_by("-versi").first()
    if lama and not versi_baru:
        raise ValueError(f"{bulan:%Y-%m} sudah memiliki draf. Gunakan --versi-baru untuk menambah versi.")
    bulan_lalu = (bulan - HARI).replace(day=1)
    riwayat = versi_bulan_lalu(bulan)
    induk = riwayat.filter(status="resmi").first()
    if histori_draf is not None:
        if induk or not settings.MODE_SIMULASI:
            raise ValueError("Histori draf hanya dapat dipilih dalam simulasi jika bulan sebelumnya belum disahkan.")
        induk = riwayat.filter(status="draf", revisi__isnull=True, versi=histori_draf).first()
        if not induk:
            raise ValueError("Versi draf histori yang dipilih tidak tersedia.")
    elif not induk and riwayat.exists():
        raise ValueError("Bulan sebelumnya belum memiliki jadwal disahkan. Sahkan dahulu atau pilih histori draf dalam simulasi.")
    if induk:
        if tanpa or ringkasan is not None:
            raise ValueError("Bulan sebelumnya sudah tersimpan. Gunakan histori versi tersimpan.")
        histori, sumber = histori_dari(induk), "tersimpan"
    elif ringkasan is not None:
        kode = dict(Personel.objects.values_list("nip_nrp", "pk"))
        histori, sumber = Histori.baca(ringkasan, bulan_lalu, kode), "ringkasan"
    elif tanpa:
        histori, sumber = Histori(), "kosong"
    elif lama:
        histori, sumber = baca_versi(lama)[0].histori, lama.sumber_histori
    else:
        raise ValueError("Pilih --tanpa-histori atau --histori FILE untuk periode pertama.")

    data = Masukan.saat_ini(bulan, histori, catatan_aktif=catatan_aktif)
    rencana = susun(data, detik)
    pastikan_sah(data, rencana)
    for d, pasangan in rencana.berlaku.items():
        if rencana.dasar[d] != pasangan:
            rencana.alasan[d] = "Petugas dasar berhalangan pada shift Kamis wajib."
    return simpan_versi(data, rencana, lama.versi + 1 if lama else 1, induk, sumber, aksi=aksi)


@transaction.atomic
def simpan_versi(data, rencana, nomor, induk, sumber, *, aksi=None, revisi=False):
    bulan_lalu = (data.bulan - HARI).replace(day=1)
    versi = VersiJadwal.objects.create(
        periode=data.bulan, versi=nomor, sebelumnya=induk, sumber_histori=sumber,
        histori=data.histori.ringkasan(bulan_lalu, {i: i for i in data.orang}) if data.histori.dasar else {},
        jam=data.jam, personel=data.orang, tersedia={d.isoformat(): sorted(ids) for d, ids in data.tersedia.items()},
        optimal=rencana.optimal, aksi_pembuatan=aksi,
    )
    PasanganBulanan.objects.bulk_create([
        PasanganBulanan(versi=versi, pa_id=pa, anggota_id=ag) for pa, ag in sorted(rencana.pasangan)
    ])
    shift = []
    for d, (pa, ag) in rencana.dasar.items():
        pa_aktif, ag_aktif = rencana.berlaku[d]
        shift.append(Shift(
            versi=versi, tanggal=d, dasar_pa_id=pa, dasar_anggota_id=ag,
            berlaku_pa_id=pa_aktif, berlaku_anggota_id=ag_aktif,
            alasan=rencana.alasan.get(d, ""), snapshot_berlaku=rencana.snapshot_berlaku.get(d),
        ))
    Shift.objects.bulk_create(shift)
    KewajibanKamis.objects.bulk_create([
        KewajibanKamis(sabtu=s, kamis=s.tanggal + 5 * HARI) for s in shift if s.tanggal.weekday() == 5
    ])
    # Baca ulang isi tabel di transaksi yang sama agar kegagalan pemetaan juga membatalkan draf.
    pasti = VersiJadwal.objects.get(pk=versi.pk)
    pastikan_sah(*baca_versi(pasti), arsip=revisi)
    return pasti
