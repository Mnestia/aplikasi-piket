from django.db import models

PEJABAT_PENGESAH = "Kapussiber Inteltekhan BIK Intelhan Kemhan"
JUDUL_JADWAL = "Daftar Petugas Piket Kantor"

class PengaturanDokumen(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    judul = models.CharField("judul dokumen", max_length=160, default=JUDUL_JADWAL)
    kop = models.TextField("kop instansi", max_length=360, blank=True,
                           help_text="Tulis baris kop sesuai naskah kantor. Pisahkan tiap baris dengan Enter.")
    pejabat_pengesah = models.CharField(
        "jabatan pejabat pengesah", max_length=160, default=PEJABAT_PENGESAH,
    )
    nama_pejabat = models.CharField("nama pejabat", max_length=120, blank=True)
    pangkat_pejabat = models.CharField("pangkat/golongan pejabat", max_length=80, blank=True)
    identitas_pejabat = models.CharField("NRP/NIP pejabat", max_length=32, blank=True)
    keterangan = models.CharField("keterangan dokumen", max_length=250, blank=True)

    class Meta:
        verbose_name = verbose_name_plural = "pengaturan dokumen"
        constraints = [models.CheckConstraint(condition=models.Q(pk=1), name="satu_pengaturan_dokumen")]

    def __str__(self):
        return self.judul


class CetakanJadwal(models.Model):
    versi = models.ForeignKey("penjadwalan.VersiJadwal", on_delete=models.PROTECT)
    disahkan = models.BooleanField()
    pdf = models.BinaryField()
    draf_lama = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["versi", "disahkan", "draf_lama"], name="unik_edisi_cetakan")]
