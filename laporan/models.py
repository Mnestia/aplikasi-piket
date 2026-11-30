from django.db import models

PEJABAT_PENGESAH = "Kapussiber Inteltekhan BIK Intelhan Kemhan"

class PengaturanDokumen(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    judul = models.CharField("judul dokumen", max_length=160, default="Jadwal Piket Kantor")
    pejabat_pengesah = models.CharField(
        "jabatan pejabat pengesah", max_length=160, default=PEJABAT_PENGESAH,
    )

    class Meta:
        verbose_name = verbose_name_plural = "pengaturan dokumen"
        constraints = [models.CheckConstraint(condition=models.Q(pk=1), name="satu_pengaturan_dokumen")]

    def __str__(self):
        return self.judul


class CetakanJadwal(models.Model):
    versi = models.ForeignKey("penjadwalan.VersiJadwal", on_delete=models.PROTECT)
    disahkan = models.BooleanField()
    pdf = models.BinaryField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["versi", "disahkan"], name="unik_cetakan_per_versi")]
