from django.contrib import admin


class PengaturanAdmin(admin.ModelAdmin):
    """Baris pengaturan dibuat sekali oleh migration."""

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
