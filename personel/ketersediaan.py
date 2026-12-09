from datetime import datetime, time
from zoneinfo import ZoneInfo

from django.db.models import Q
from django.utils import timezone

WIB = ZoneInfo("Asia/Jakarta")


def periode_beririsan(mulai, selesai):
    aktif = Q(dibatalkan=False) & (Q(selesai__isnull=True) | Q(selesai__gt=mulai))
    return aktif if selesai is None else aktif & Q(mulai__lt=selesai)


def tersedia_untuk_shift(personel, mulai, selesai):
    """Periksa seluruh interval [mulai, selesai). Kedua datetime wajib berzona waktu."""
    for batas in (mulai, selesai):
        if not isinstance(batas, datetime) or timezone.is_naive(batas):
            raise ValueError("Batas waktu shift harus berupa datetime dengan zona waktu.")
    mulai = mulai.astimezone(WIB)
    selesai = selesai.astimezone(WIB)
    if selesai <= mulai:
        raise ValueError("Waktu selesai shift harus sesudah waktu mulai.")

    if personel.pindah_mulai:
        batas_pindah = datetime.combine(personel.pindah_mulai, time.min, WIB)
        if mulai.date() >= personel.pindah_mulai or selesai > batas_pindah:
            return False

    if hasattr(personel, "periode_absen"):
        return not any(a.beririsan(mulai, selesai) for a in personel.periode_absen)
    return not personel.ketidakhadiran.filter(periode_beririsan(mulai, selesai)).exists()
