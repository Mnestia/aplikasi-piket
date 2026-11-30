import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from penjadwalan.arsip import histori_dari
from penjadwalan.models import VersiJadwal
from penjadwalan.pengesahan import masalah_operasional
from penjadwalan.ringkasan import tampilkan
from .buat_jadwal import periode


class Command(BaseCommand):
    help = "Audit draf dari arsip versi dan tampilkan penugasan dasar serta berlaku."

    def add_arguments(self, parser):
        parser.add_argument("bulan", type=periode)
        parser.add_argument("--versi", type=int)
        parser.add_argument("--rincian", action="store_true")
        parser.add_argument("--operasional", action="store_true", help="Periksa juga konflik dengan data dan histori resmi terkini.")
        parser.add_argument("--ekspor-histori", type=Path)

    def handle(self, *args, **o):
        versi = VersiJadwal.objects.filter(periode=o["bulan"]).order_by("-versi")
        if o["versi"] is not None:
            versi = versi.filter(versi=o["versi"])
        v = versi.first()
        if v is None:
            raise CommandError("Draf bulan/versi tersebut belum tersimpan.")
        try:
            tampilkan(v, self.stdout.write, o["rincian"])
            if o["operasional"]:
                masalah = masalah_operasional(v)
                if masalah:
                    raise CommandError("\n".join(masalah))
                self.stdout.write("Pemeriksaan operasional lulus.")
            if o["ekspor_histori"]:
                kode = {int(i): p["nip_nrp"] for i, p in v.personel.items()}
                ringkasan = histori_dari(v).ringkasan(v.periode, kode)
                with o["ekspor_histori"].open("x", encoding="utf-8") as f:
                    json.dump(ringkasan, f, indent=2, ensure_ascii=False)
                    f.write("\n")
        except (ValueError, OSError) as exc:
            raise CommandError(str(exc)) from exc
