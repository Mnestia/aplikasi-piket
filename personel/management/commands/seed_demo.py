from datetime import date, datetime

from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from personel.ketersediaan import WIB
from personel.models import Ketidakhadiran, Pangkat, Personel


# Nomor tetap ini membentuk NIP/NRP 000SIM001–000SIM036.
NAMA_DEMO = {
    1: "Arga Pradana",
    2: "Aditya Nugraha",
    3: "Dimas Wicaksana",
    4: "Rangga Kurniawan",
    5: "Fajar Mahendra",
    6: "Farhan Ramadhan",
    7: "Bagas Samudra",
    8: "Wisnu Hermawan",
    9: "Rizki Adinata",
    10: "Joko Wiyono",
    11: "Bayu Pamungkas",
    12: "Agung Setiawan",
    13: "Raka Wibisana",
    14: "Fikri Maulana",
    15: "Yudha Prasetya",
    16: "Arya Pramudya",
    17: "Galih Saputra",
    18: "Wahyu Setyawan",
    19: "Bima Aryasatya",
    20: "Bambang Permadi",
    21: "Gilang Wiratama",
    22: "Irfan Firmansyah",
    23: "Ilham Pambudi",
    24: "Kevin Alamsyah",
    25: "Tegar Adiwijaya",
    26: "Satrio Wibowo",
    27: "Arief Daniswara",
    28: "Dedi Hartanto",
    29: "Surya Kartanegara",
    30: "Yusuf Haikal",
    31: "Damar Kuswanto",
    32: "Agus Pranoto",
    33: "Reza Alfarizi",
    34: "Arman Wijaya",
    35: "Hendra Baskara",
    36: "Aditama Laksono",
}


# Nama bawaan pada rilis sebelumnya, hanya untuk identitas yang berganti nama.
NAMA_DEMO_SEBELUMNYA = {
    2: "Nadia Larasati",
    4: "Sekar Ayuningtyas",
    6: "Ratih Kurniasari",
    8: "Intan Puspitasari",
    10: "Ayu Kirana",
    12: "Melati Kusumadewi",
    14: "Nisa Rahmadani",
    16: "Laras Pertiwi",
    18: "Anindya Paramesti",
    20: "Dian Maharani",
    22: "Soraya Kinasih",
    24: "Wulan Purnamasari",
    26: "Rani Cahyaningrum",
    28: "Vina Handayani",
    30: "Aulia Pramesti",
    32: "Fitri Wulandari",
    34: "Citra Anggraini",
    36: "Maya Kartikasari",
}


class Command(BaseCommand):
    help = "Siapkan data piket fiktif Desember 2026 dan perbarui nama bawaan demo lama."

    def handle(self, *args, **options):
        try:
            with transaction.atomic():
                jumlah_diubah = self.isi_demo()
        except IntegrityError as exc:
            raise CommandError(
                "Identitas demo berbenturan dengan data yang sudah ada. Seluruh perubahan dibatalkan."
            ) from exc
        self.stdout.write(self.style.SUCCESS(
            "Demo Desember 2026 siap: 36 personel, 6 pangkat, 5 periode. "
            f"Nama bawaan lama yang diperbarui: {jumlah_diubah}."
        ))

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
        jumlah_diubah = 0
        pindah = {35: date(2026, 11, 15), 36: date(2026, 12, 1)}
        for nomor, nama in NAMA_DEMO.items():
            nip_nrp = f"000SIM{nomor:03}"
            nama_lama = [f"Petugas Simulasi {nomor:02}"]
            if nomor in NAMA_DEMO_SEBELUMNYA:
                nama_lama.append(NAMA_DEMO_SEBELUMNYA[nomor])
            bawaan = Personel.objects.filter(nip_nrp=nip_nrp)
            jumlah_diubah += bawaan.filter(nama__in=nama_lama).update(nama=nama)
            orang = bawaan.filter(nama=nama).first()
            if orang is None:
                # Kode tetap mengenali baris demo saat operator mengubah nama atau NIP/NRP.
                orang, _ = Personel.objects.get_or_create(
                    kode_demo=f"sim-{nomor:02}", defaults={
                        "nama": nama, "nip_nrp": nip_nrp,
                        "pangkat": pangkat_demo[(nomor - 1) % len(pangkat_demo)],
                        "pindah_mulai": pindah.get(nomor),
                    },
                )
            personel[nomor] = orang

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
        return jumlah_diubah
