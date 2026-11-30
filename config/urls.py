from django.contrib import admin
from django.urls import include, path

from penjadwalan.views import beranda

admin.site.site_header = "Administrasi Piket Kantor"
admin.site.site_title = "Administrasi Piket Kantor"
admin.site.index_title = "Pengaturan kantor"

urlpatterns = [
    path("", beranda, name="beranda"),
    path("admin/", admin.site.urls),
    path("", include("personel.urls")),
]
