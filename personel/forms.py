from datetime import datetime, time, timedelta

from django import forms
from django.utils import timezone

from .ketersediaan import WIB
from .models import Ketidakhadiran, Pangkat, Personel


def input_tanggal():
    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


def input_waktu():
    return forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"})


class PangkatForm(forms.ModelForm):
    class Meta:
        model = Pangkat
        fields = ["kelompok", "nama", "tingkat"]


class PersonelForm(forms.ModelForm):
    class Meta:
        model = Personel
        fields = ["nama", "nip_nrp", "pangkat", "pindah_mulai"]
        widgets = {"pindah_mulai": input_tanggal()}


class TanggalShiftForm(forms.Form):
    tanggal = forms.DateField(label="Tanggal mulai shift", widget=input_tanggal())


class KetidakhadiranForm(forms.ModelForm):
    mulai = forms.DateTimeField(label="Waktu mulai (WIB)", required=False, widget=input_waktu())
    selesai = forms.DateTimeField(
        label="Waktu selesai / kembali (WIB)", required=False, widget=input_waktu(),
        help_text="Personel sudah boleh bertugas tepat pada waktu selesai. Kosongkan hanya untuk BP terbuka.",
    )
    tanggal_awal = forms.DateField(label="Tanggal pertama", required=False, widget=input_tanggal())
    tanggal_akhir = forms.DateField(
        label="Tanggal terakhir (termasuk)", required=False, widget=input_tanggal(),
        help_text="Periode selesai pukul 00.00 WIB sehari setelah tanggal ini. Kosongkan hanya untuk BP terbuka.",
    )

    class Meta:
        model = Ketidakhadiran
        fields = ["personel", "jenis", "sehari_penuh", "tanggal_awal", "tanggal_akhir", "mulai", "selesai",
                  "keterangan", "dibatalkan"]
        widgets = {"keterangan": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"sehari_penuh": "Pilih tanggal untuk sehari penuh atau gunakan waktu mulai dan selesai untuk sebagian hari."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial["tanggal_awal"] = timezone.localtime(self.instance.mulai, WIB).date()
            if self.instance.sehari_penuh and self.instance.selesai:
                self.initial["tanggal_akhir"] = timezone.localtime(self.instance.selesai, WIB).date() - timedelta(days=1)
        else:
            del self.fields["dibatalkan"]

    def clean(self):
        data = super().clean()
        penuh = data.get("sehari_penuh")
        awal = "tanggal_awal" if penuh else "mulai"
        akhir = "tanggal_akhir" if penuh else "selesai"
        if not data.get(awal):
            self.add_error(awal, "Isi awal periode ketidakhadiran.")
        if not data.get(akhir) and data.get("jenis") != Ketidakhadiran.Jenis.BP:
            self.add_error(akhir, "Isi akhir periode. Hanya BP yang boleh terbuka.")

        if penuh:
            if data.get(awal):
                data["mulai"] = datetime.combine(data[awal], time.min, WIB)
            data["selesai"] = None
            if data.get(akhir):
                try:
                    data["selesai"] = datetime.combine(data[akhir] + timedelta(days=1), time.min, WIB)
                except OverflowError:
                    self.add_error(akhir, "Tanggal terakhir terlalu jauh.")
        if data.get("mulai") and data.get("selesai") and data["selesai"] <= data["mulai"]:
            self.add_error(akhir, "Akhir periode harus sesudah waktu mulai.")
        return data
