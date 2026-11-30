from django.contrib import admin

from config.admin import PengaturanAdmin
from .models import PengaturanDokumen

admin.site.register(PengaturanDokumen, PengaturanAdmin)
