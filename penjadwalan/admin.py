from django.contrib import admin

from config.admin import PengaturanAdmin
from .models import HariLibur, PengaturanPiket

admin.site.register(HariLibur)
admin.site.register(PengaturanPiket, PengaturanAdmin)
