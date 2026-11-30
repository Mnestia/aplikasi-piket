from datetime import time

from django.conf import settings
from django.db import models


class HariLibur(models.Model):
    tanggal = models.DateField(unique=True)
    nama = models.CharField("nama hari libur", max_length=120)

    class Meta:
        ordering = ["tanggal"]
        verbose_name = verbose_name_plural = "hari libur"

    def __str__(self):
        return f"{self.tanggal:%d-%m-%Y} · {self.nama}"


class PengaturanPiket(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    jam_serah_terima = models.TimeField("jam serah terima (WIB)", default=time(8))

    class Meta:
        verbose_name = verbose_name_plural = "pengaturan piket"
        constraints = [models.CheckConstraint(condition=models.Q(pk=1), name="satu_pengaturan_piket")]

    def __str__(self):
        return f"Serah terima pukul {self.jam_serah_terima:%H.%M} WIB"


class VersiJadwal(models.Model):
    class Status(models.TextChoices):
        DRAF = "draf", "Draf"
        RESMI = "resmi", "Resmi aktif"
        ARSIP = "arsip", "Arsip resmi"

    periode = models.DateField()
    versi = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status, default=Status.DRAF)
    aksi_pembuatan = models.UUIDField(null=True, unique=True, editable=False)
    diperiksa = models.DateTimeField(null=True)
    masalah = models.JSONField(default=list)
    dibuat = models.DateTimeField(auto_now_add=True)
    sebelumnya = models.ForeignKey("self", null=True, on_delete=models.PROTECT)
    sumber_histori = models.CharField(max_length=16)
    histori = models.JSONField()
    jam = models.TimeField()
    # Kunci adalah PK personel saat penyusunan. Semua keluaran riwayat membaca salinan ini.
    personel = models.JSONField()
    tersedia = models.JSONField()
    optimal = models.BooleanField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["periode", "versi"], name="unik_versi_bulanan"),
            models.UniqueConstraint(fields=["periode"], condition=models.Q(status="resmi"), name="satu_versi_resmi"),
        ]


class Pengesahan(models.Model):
    versi = models.OneToOneField(VersiJadwal, on_delete=models.PROTECT, related_name="pengesahan")
    pejabat = models.CharField(max_length=160)
    tanggal = models.DateField()
    referensi = models.CharField(max_length=200, blank=True)
    nomor_dokumen = models.CharField(max_length=100, blank=True)
    tanggal_dokumen = models.DateField(null=True, blank=True)
    pencatat = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    dicatat = models.DateTimeField(auto_now_add=True)


class PasanganBulanan(models.Model):
    versi = models.ForeignKey(VersiJadwal, related_name="pasangan", on_delete=models.CASCADE)
    pa = models.ForeignKey("personel.Personel", related_name="+", on_delete=models.PROTECT)
    anggota = models.ForeignKey("personel.Personel", related_name="+", on_delete=models.PROTECT)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["versi", "pa", "anggota"], name="unik_pasangan_versi")]


class Shift(models.Model):
    versi = models.ForeignKey(VersiJadwal, related_name="shift", on_delete=models.CASCADE)
    tanggal = models.DateField()
    dasar_pa = models.ForeignKey("personel.Personel", related_name="+", on_delete=models.PROTECT)
    dasar_anggota = models.ForeignKey("personel.Personel", related_name="+", on_delete=models.PROTECT)
    berlaku_pa = models.ForeignKey("personel.Personel", related_name="+", on_delete=models.PROTECT)
    berlaku_anggota = models.ForeignKey("personel.Personel", related_name="+", on_delete=models.PROTECT)
    alasan = models.CharField(max_length=200, blank=True)
    snapshot_berlaku = models.JSONField(null=True)

    class Meta:
        ordering = ["tanggal"]
        constraints = [models.UniqueConstraint(fields=["versi", "tanggal"], name="unik_shift_versi")]


class KewajibanKamis(models.Model):
    # Dua kursi selalu berasal dari penugasan DASAR pada Sabtu versi ini.
    sabtu = models.OneToOneField(Shift, on_delete=models.CASCADE)
    kamis = models.DateField()


class RevisiPetugas(models.Model):
    versi = models.OneToOneField(VersiJadwal, on_delete=models.PROTECT, related_name="revisi")
    asal = models.ForeignKey(VersiJadwal, on_delete=models.PROTECT, related_name="revisi_lanjutan")
    alasan = models.CharField(max_length=200)
    pencatat = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    nama_pencatat = models.CharField(max_length=150)
    absen = models.ForeignKey("personel.Ketidakhadiran", null=True, on_delete=models.SET_NULL)
