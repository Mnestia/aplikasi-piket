from django.conf import settings


def mode_kerja(request):
    return {"mode_simulasi": settings.MODE_SIMULASI}
