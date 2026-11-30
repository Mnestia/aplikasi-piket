from django.urls import path

from penjadwalan.views import beranda

urlpatterns = [path("", beranda, name="beranda")]
