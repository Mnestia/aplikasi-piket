from datetime import date, datetime

from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from personel.ketersediaan import WIB
from personel.models import Ketidakhadiran, Pangkat, Personel


class Command(BaseCommand):
    help = "Tambahkan data piket fiktif untuk Desember 2026. Pertahankan semua baris yang sudah ada."

    def handle(self, *args, **options):
        try:
            with transaction.atomic():
                self.isi_demo()
        except IntegrityError as exc:
            raise CommandError(
                "Identitas demo berbenturan dengan data yang sudah ada. Seluruh penambahan dibatalkan."
            ) from exc
        self.stdout.write(self.style.SUCCESS("Demo Desember 2026 siap: 36 personel, 6 pangkat, 5 periode."))

    def isi_demo(self):
        pangkat_demo = []
        for kode, kelompok, nama, tingkat in [
            ("serda", "TNI", "Sersan Dua", 1), ("pengatur", "PNS", "Pengatur (II/c)", 2),
            ("sertu", "TNI", "Sersan Satu", 3), ("pelda", "TNI", "Pembantu Letnan Dua", 4),
            ("penata", "PNS", "Penata Muda (III/a)", 5), ("letda", "TNI", "Letnan Dua", 6),
        ]:
            pangkat, _ = Pangkat.objects.get_or_create(
                kode_demo=kode, defaults={"kelompok": kelompok, "nama": nama, "tingkat": tingkat},
            )
            pangkat_demo.append(pangkat)

        personel = {}
        pindah = {35: date(2026, 11, 15), 36: date(2026, 12, 1)}
        for nomor in range(1, 37):
            personel[nomor], _ = Personel.objects.get_or_create(
                kode_demo=f"sim-{nomor:02}", defaults={
                    "nama": f"Petugas Simulasi {nomor:02}", "nip_nrp": f"000SIM{nomor:03}",
                    "pangkat": pangkat_demo[(nomor - 1) % len(pangkat_demo)], "pindah_mulai": pindah.get(nomor),
                },
            )

        for nomor, jenis, mulai, selesai, penuh in [
            (1, "cuti", datetime(2026, 12, 7), datetime(2026, 12, 10), True),
            (2, "dinas", datetime(2026, 12, 12, 13), datetime(2026, 12, 13, 8), False),
            (3, "pendidikan", datetime(2026, 12, 14), datetime(2026, 12, 19), True),
            (33, "bp", datetime(2026, 11, 30, 8), None, False),
            (34, "bp", datetime(2026, 11, 25, 8), datetime(2027, 1, 1, 8), False),
        ]:
            Ketidakhadiran.objects.get_or_create(
                kode_demo=f"periode-{nomor:02}", defaults={
                    "personel": personel[nomor], "jenis": jenis, "mulai": mulai.replace(tzinfo=WIB),
                    "selesai": selesai.replace(tzinfo=WIB) if selesai else None,
                    "sehari_penuh": penuh, "keterangan": "Contoh fiktif untuk simulasi Desember 2026.",
                },
            )
