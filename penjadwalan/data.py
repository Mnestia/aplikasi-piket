from calendar import monthrange
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

from personel.ketersediaan import WIB, periode_beririsan, tersedia_untuk_shift
from personel.models import Ketidakhadiran, Personel
from .models import PengaturanPiket

HARI = timedelta(days=1)


def kalender(bulan):
    return [bulan.replace(day=i) for i in range(1, monthrange(bulan.year, bulan.month)[1] + 1)]


def rentang_shift_bulan(bulan):
    jam = PengaturanPiket.objects.get(pk=1).jam_serah_terima
    return datetime.combine(bulan, jam, WIB), datetime.combine(kalender(bulan)[-1] + HARI, jam, WIB)


def catatan_aktif_bulan(bulan):
    return Ketidakhadiran.objects.filter(periode_beririsan(*rentang_shift_bulan(bulan))).select_related(
        "personel").order_by("personel__nama", "mulai", "pk")


def identitas(pasangan):
    return tuple(sorted(pasangan))


@dataclass
class Histori:
    pasangan: set = field(default_factory=set)
    dasar: dict = field(default_factory=dict)
    lintas: dict = field(default_factory=dict)

    def ringkasan(self, bulan, kode):
        def kursi(p):
            return [kode[i] for i in p]
        return {
            "periode": bulan.strftime("%Y-%m"),
            "pasangan": [kursi(p) for p in sorted(self.pasangan)],
            "dasar": {d.isoformat(): kursi(p) for d, p in sorted(self.dasar.items())},
            "kamis_lintas": {d.isoformat(): kursi(p) for d, p in sorted(self.lintas.items())},
        }

    @classmethod
    def baca(cls, data, bulan, kode):
        """Baca ringkasan bulan sebelumnya. kode memetakan NIP/NRP (atau PK arsip) ke PK."""
        def kursi(p):
            if not isinstance(p, list) or len(p) != 2 or p[0] == p[1]:
                raise ValueError("Setiap pasangan histori harus berisi dua identitas berbeda.")
            try:
                return tuple(kode[i] for i in p)
            except (KeyError, TypeError) as exc:
                raise ValueError(f"Identitas histori tidak dikenal: {p!r}") from exc

        try:
            if data["periode"] != bulan.strftime("%Y-%m"):
                raise ValueError("Periode ringkasan harus tepat satu bulan sebelum bulan tujuan.")
            daftar = [identitas(kursi(p)) for p in data["pasangan"]]
            dasar = {date.fromisoformat(d): kursi(p) for d, p in data["dasar"].items()}
            lintas = {date.fromisoformat(d): kursi(p) for d, p in data["kamis_lintas"].items()}
        except (AttributeError, KeyError, TypeError) as exc:
            raise ValueError("Struktur ringkasan histori tidak lengkap atau tidak sesuai.") from exc
        if len({i for p in daftar for i in p}) != 2 * len(daftar):
            raise ValueError("Pasangan bulanan dalam histori tidak tetap.")
        if set(dasar) != set(kalender(bulan)):
            raise ValueError("Histori harus mencakup semua tanggal bulan sebelumnya.")
        sabtu = set()
        wajib = {}
        dipakai = set()
        for d, p in sorted(dasar.items()):
            kunci = identitas(p)
            # Kamis pertama dapat berasal dari Sabtu pada bulan sebelum histori.
            if not (d.weekday() == 3 and d.day <= 5):
                if kunci not in daftar:
                    raise ValueError(f"{d}: pasangan dasar tidak ada dalam daftar pasangan bulanan.")
            if kunci in daftar:
                dipakai.add(kunci)
            if d.weekday() == 5:
                if sabtu.intersection(p):
                    raise ValueError(f"{d}: Sabtu dasar berulang dalam histori.")
                sabtu.update(p)
                kamis = d + 5 * HARI
                if kamis.month != d.month:
                    wajib[kamis] = kunci
                elif identitas(dasar[kamis]) != kunci:
                    raise ValueError(f"{kamis}: kewajiban Kamis histori tidak sesuai.")
                for jeda in range(1, 5):
                    if set(p).intersection(dasar.get(d + jeda * HARI, ())):
                        raise ValueError(f"{d}: jeda Minggu–Rabu dalam histori dilanggar.")
        if dipakai != set(daftar) or wajib != {d: identitas(p) for d, p in lintas.items()}:
            raise ValueError("Daftar pasangan atau kewajiban Kamis tidak sesuai dengan shift dasar histori.")
        return cls(set(daftar), dasar, lintas)


@dataclass
class Masukan:
    bulan: date
    jam: time
    orang: dict
    tersedia: dict
    histori: Histori

    def peran(self, pasangan):
        return tuple(sorted(pasangan, key=lambda i: self.orang[i]["tingkat"], reverse=True))

    @classmethod
    def saat_ini(cls, bulan, histori, *, catatan_aktif=None):
        jam = PengaturanPiket.objects.get(pk=1).jam_serah_terima
        per_orang = defaultdict(list)
        if catatan_aktif is None:
            catatan_aktif = catatan_aktif_bulan(bulan)
        for entri in catatan_aktif:
            per_orang[entri.personel_id].append(entri)
        daftar = list(Personel.objects.select_related("pangkat").order_by("pk"))
        orang = {}
        for p in daftar:
            p.periode_absen = per_orang[p.pk]
            orang[p.pk] = {"nama_personel": p.nama, "nip_nrp": p.nip_nrp, **p.pangkat.snapshot(),
                           "ketidakhadiran": [a.snapshot() for a in p.periode_absen]}
        tersedia = {}
        for d in kalender(bulan):
            mulai = datetime.combine(d, jam, WIB)
            tersedia[d] = {p.pk for p in daftar if tersedia_untuk_shift(p, mulai, mulai + HARI)}
        return cls(bulan, jam, orang, tersedia, histori)


@dataclass
class Rencana:
    pasangan: set
    dasar: dict
    berlaku: dict
    kewajiban: dict
    optimal: bool = False
    alasan: dict = field(default_factory=dict)
    snapshot_berlaku: dict = field(default_factory=dict)

    def orang_berlaku(self, data, tanggal):
        return self.snapshot_berlaku.get(tanggal, data.orang)
