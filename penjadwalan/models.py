from datetime import time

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
