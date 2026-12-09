from django.contrib import admin
from django.urls import include, path
from config.akses import MasukOperator
from laporan.pdf import unduh

from penjadwalan.views import aturan_piket
from penjadwalan import operator, operator_revisi, pengecualian

admin.site.site_header = "Administrasi Piket Kantor"
admin.site.site_title = "Administrasi Piket Kantor"
admin.site.index_title = "Pengaturan kantor"

masuk = MasukOperator.as_view()
urlpatterns = [
    path("", masuk, name="beranda"),
    path("login/", masuk, name="login"),
    # staff_member_required dan Pengaturan menggunakan alamat login Django Admin.
    path("admin/login/", masuk),
    path("aturan-piket/", aturan_piket, name="aturan_piket"),
    path("dashboard/", operator.dashboard, name="dashboard"),
    path("jadwal/", operator.bulanan, name="jadwal_bulanan"),
    path("jadwal/buat/", operator.buat, name="buat_jadwal"),
    path("jadwal/ketidakhadiran/tambah/", pengecualian.catat_absen_draf, name="catat_absen_draf"),
    path("jadwal/ketidakhadiran/<int:pk>/batalkan/", pengecualian.batalkan_absen_draf, name="batalkan_absen_draf"),
    path("jadwal/shift/<int:pk>/ganti/<int:orang>/", operator_revisi.ganti, name="ganti_shift"),
    path("ketidakhadiran/<int:pk>/ganti/", operator_revisi.ganti, name="ganti_rentang"),
    path("jadwal/versi/<int:pk>/", operator.detail, name="detail_jadwal"),
    path("jadwal/versi/<int:pk>/pdf/<str:edisi>/", unduh, name="pdf_jadwal"),
    path("jadwal/versi/<int:pk>/periksa/", operator.periksa, name="periksa_jadwal"),
    path("jadwal/versi/<int:pk>/pengesahan/", operator.sahkan, name="catat_pengesahan"),
    path("admin/", admin.site.urls),
    path("", include("personel.urls")),
]
