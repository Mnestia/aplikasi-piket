from django.db import models
from django.db.models import F, Q

from .ketersediaan import WIB


class Pangkat(models.Model):
    class Kelompok(models.TextChoices):
        TNI = "TNI", "TNI"
        PNS = "PNS", "PNS"

    nama = models.CharField("pangkat/golongan", max_length=80)
    kelompok = models.CharField(max_length=3, choices=Kelompok)
    tingkat = models.PositiveIntegerField(
        help_text="Angka lebih besar berarti tingkat lebih tinggi. Tingkat yang setara boleh memakai angka yang sama."
    )
    kode_demo = models.CharField(max_length=30, unique=True, null=True, editable=False)

    class Meta:
        ordering = ["-tingkat", "kelompok", "nama"]
        constraints = [
            models.UniqueConstraint(fields=["kelompok", "nama"], name="pangkat_nama_per_kelompok"),
        ]

    def __str__(self):
        return f"{self.nama} ({self.kelompok}, tingkat {self.tingkat})"

    def snapshot(self):
        """Salin nilai ini ke rekaman penugasan saat disahkan pada tahap berikutnya."""
        return {"nama": self.nama, "kelompok": self.kelompok, "tingkat": self.tingkat}


class Personel(models.Model):
    nama = models.CharField(max_length=120)
    nip_nrp = models.CharField("NIP/NRP", max_length=32, unique=True)
    pangkat = models.ForeignKey(Pangkat, on_delete=models.PROTECT, verbose_name="pangkat/golongan")
    pindah_mulai = models.DateField(
        "tanggal efektif pindah tugas", null=True, blank=True,
        help_text="Kosongkan jika belum pindah. Pindah berlaku pukul 00.00 WIB pada tanggal ini.",
    )
    kode_demo = models.CharField(max_length=30, unique=True, null=True, editable=False)

    class Meta:
        ordering = ["nama", "nip_nrp"]

    def __str__(self):
        return f"{self.nama} ({self.nip_nrp})"


class Ketidakhadiran(models.Model):
    class Jenis(models.TextChoices):
        CUTI = "cuti", "Cuti"
        DINAS = "dinas", "Dinas luar"
        PENDIDIKAN = "pendidikan", "Pendidikan"
        BP = "bp", "BP"

    personel = models.ForeignKey(Personel, on_delete=models.PROTECT, related_name="ketidakhadiran")
    jenis = models.CharField(max_length=12, choices=Jenis)
    sehari_penuh = models.BooleanField(default=False)
    mulai = models.DateTimeField()
    selesai = models.DateTimeField(blank=True, null=True)
    keterangan = models.TextField(blank=True)
    dibatalkan = models.BooleanField("Batalkan catatan ini", default=False,
                                     help_text="Catatan yang dibatalkan tetap tersimpan dan tidak menghalangi penugasan.")
    aksi_pencatatan = models.UUIDField(null=True, unique=True, editable=False)
    kode_demo = models.CharField(max_length=30, unique=True, null=True, editable=False)

    class Meta:
        ordering = ["-mulai", "pk"]
        indexes = [models.Index(fields=["personel", "mulai"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(selesai__isnull=False) | Q(jenis="bp"),
                name="hanya_bp_terbuka", violation_error_message="Hanya BP yang boleh tanpa waktu selesai.",
            ),
            models.CheckConstraint(
                condition=Q(selesai__isnull=True) | Q(selesai__gt=F("mulai")),
                name="periode_berurutan", violation_error_message="Waktu selesai harus sesudah waktu mulai.",
            ),
        ]

    def beririsan(self, mulai, selesai):
        return not self.dibatalkan and self.mulai < selesai and (self.selesai is None or self.selesai > mulai)

    def snapshot(self):
        return {"id": self.pk, "jenis": self.get_jenis_display(), "mulai": self.mulai.astimezone(WIB).isoformat(),
                "selesai": self.selesai.astimezone(WIB).isoformat() if self.selesai else None,
                "sehari_penuh": self.sehari_penuh, "keterangan": self.keterangan}
