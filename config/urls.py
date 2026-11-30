from django.contrib import admin
from django.urls import include, path
from laporan.pdf import unduh

from penjadwalan.views import beranda
from penjadwalan import operator, operator_revisi

admin.site.site_header = "Administrasi Piket Kantor"
admin.site.site_title = "Administrasi Piket Kantor"
admin.site.index_title = "Pengaturan kantor"

urlpatterns = [
    path("", beranda, name="beranda"),
    path("dashboard/", operator.dashboard, name="dashboard"),
    path("jadwal/", operator.bulanan, name="jadwal_bulanan"),
    path("jadwal/buat/", operator.buat, name="buat_jadwal"),
    path("jadwal/shift/<int:pk>/ganti/<int:orang>/", operator_revisi.ganti, name="ganti_shift"),
    path("ketidakhadiran/<int:pk>/ganti/", operator_revisi.ganti, name="ganti_rentang"),
    path("jadwal/versi/<int:pk>/", operator.detail, name="detail_jadwal"),
    path("jadwal/versi/<int:pk>/pdf/<str:edisi>/", unduh, name="pdf_jadwal"),
    path("jadwal/versi/<int:pk>/periksa/", operator.periksa, name="periksa_jadwal"),
    path("jadwal/versi/<int:pk>/pengesahan/", operator.sahkan, name="catat_pengesahan"),
    path("admin/", admin.site.urls),
    path("", include("personel.urls")),
]
