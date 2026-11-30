from django.urls import path

from . import views
from .forms import KetidakhadiranForm, PangkatForm, PersonelForm

urlpatterns = [
    path("personel/", views.daftar_personel, name="personel"),
    path("pangkat/", views.daftar_pangkat, name="pangkat"),
    path("ketidakhadiran/", views.daftar_ketidakhadiran, name="ketidakhadiran"),
]

for tujuan, form_class in [
    ("personel", PersonelForm), ("pangkat", PangkatForm), ("ketidakhadiran", KetidakhadiranForm),
]:
    opsi = {"form_class": form_class, "tujuan": tujuan}
    urlpatterns += [
        path(f"{tujuan}/tambah/", views.form_operator, opsi, name=f"{tujuan}_tambah"),
        path(f"{tujuan}/<int:pk>/edit/", views.form_operator, opsi, name=f"{tujuan}_edit"),
    ]
