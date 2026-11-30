from django.conf import settings


def mode_kerja(request):
    rute = request.resolver_match.url_name if request.resolver_match else ""
    menu = (rute or "").removesuffix("_tambah").removesuffix("_edit")
    if rute in ("buat_jadwal", "detail_jadwal", "periksa_jadwal", "catat_pengesahan",
                "ganti_shift", "ganti_rentang"):
        menu = "jadwal_bulanan"
    return {
        "mode_simulasi": settings.MODE_SIMULASI,
        "menu_aktif": menu,
        "jenis_aktif": "page" if rute == menu else "location",
    }
