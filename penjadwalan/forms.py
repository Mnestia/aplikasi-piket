import json
from uuid import uuid4

from django import forms

from personel.forms import KetidakhadiranForm


class BulanForm(forms.Form):
    bulan = forms.DateField(label="Bulan dan tahun", input_formats=["%Y-%m"],
                           widget=forms.DateInput(format="%Y-%m", attrs={"type": "month"}))

    def clean_bulan(self):
        bulan = self.cleaned_data["bulan"]
        if not 1 < bulan.year < 9999:
            raise forms.ValidationError("Pilih bulan dengan rentang shift yang lengkap.")
        return bulan


class CatatanDrafForm(KetidakhadiranForm):
    tindakan_absen = forms.UUIDField(initial=uuid4, widget=forms.HiddenInput)


class DrafForm(forms.Form):
    tindakan = forms.CharField(widget=forms.HiddenInput)
    sumber = forms.ChoiceField(label="Sumber histori")
    berkas = forms.FileField(label="Ringkasan histori (.json)", required=False)
    detik = forms.FloatField(label="Batas pencarian (detik)", min_value=0.001, initial=20)

    def __init__(self, *args, resmi, bulan_awal, draf_simulasi, **kwargs):
        super().__init__(*args, **kwargs)
        if resmi:
            del self.fields["sumber"]
        else:
            opsi = [("", "Pilih sumber histori")]
            if bulan_awal:
                opsi.extend([("kosong", "Mulai tanpa histori"), ("ringkasan", "Impor JSON dari instalasi lain (lanjutan)")])
            else:
                opsi.extend((str(v.versi), f"Gunakan draf v{v.versi} untuk simulasi") for v in draf_simulasi)
            self.fields["sumber"].choices = opsi
        if not bulan_awal:
            del self.fields["berkas"]

    def clean(self):
        data = super().clean()
        berkas = data.get("berkas")
        if data.get("sumber") == "ringkasan":
            if not berkas:
                self.add_error("berkas", "Pilih berkas JSON ringkasan bulan sebelumnya.")
            else:
                try:
                    data["ringkasan"] = json.loads(berkas.read().decode("utf-8-sig"))
                    if not isinstance(data["ringkasan"], dict):
                        raise ValueError
                except (ValueError, RecursionError):
                    self.add_error("berkas", "Isi berkas harus berupa objek JSON ringkasan histori.")
        elif berkas:
            self.add_error("berkas", "Pilih sumber impor untuk menggunakan berkas ini.")
        return data


class PengesahanForm(forms.Form):
    tanggal = forms.DateField(label="Tanggal pengesahan", widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    referensi = forms.CharField(label="Referensi surat (opsional)", required=False, max_length=200)
    nomor_dokumen = forms.CharField(label="Nomor dokumen jadwal (opsional)", required=False, max_length=100)
    tanggal_dokumen = forms.DateField(label="Tanggal dokumen jadwal (opsional)", required=False,
                                      widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
