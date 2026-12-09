import json
from uuid import uuid4

from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.db import OperationalError, transaction
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.formats import date_format
from django.views.decorators.http import require_POST

from personel.ketersediaan import WIB, periode_beririsan
from personel.models import Ketidakhadiran
from .data import catatan_aktif_bulan, rentang_shift_bulan
from .forms import BulanForm, CatatanDrafForm


def label_catatan(entri):
    def waktu(nilai):
        return date_format(timezone.localtime(nilai, WIB), "j M Y, H.i") + " WIB"

    akhir = waktu(entri.selesai) if entri.selesai else "BP terbuka"
    return f"{entri.personel} · {entri.get_jenis_display()} · {waktu(entri.mulai)} sampai {akhir}"


def tanda_catatan(entri):
    isi = [entri.personel_id, str(entri.personel), entri.snapshot()]
    return salted_hmac("penjadwalan.periode-ditinjau", json.dumps(isi, sort_keys=True)).hexdigest()


def daftar_tinjauan(catatan):
    return [{"id": a.pk, "label": label_catatan(a), "tanda": tanda_catatan(a)} for a in catatan]


def hasil(request, bulan, pesan, **tambahan):
    daftar = daftar_tinjauan(catatan_aktif_bulan(bulan))
    html = render_to_string("jadwal/daftar_pengecualian.html", {"daftar_absen": daftar}, request=request)
    return JsonResponse({"daftar": html, "pesan": pesan, **tambahan})


def database_sibuk(exc):
    if "locked" not in str(exc).lower():
        raise exc
    return JsonResponse({"pesan": "Database sedang dipakai. Coba kembali setelah tindakan lain selesai."}, status=409)


@staff_member_required
@permission_required("personel.add_ketidakhadiran", raise_exception=True)
@require_POST
def catat_absen_draf(request):
    pilihan = BulanForm(request.POST)
    if not pilihan.is_valid():
        return JsonResponse({"pesan": "Bulan tujuan tidak valid. Buka kembali Jadwal Bulanan."}, status=400)
    bulan = pilihan.cleaned_data["bulan"]
    rentang = rentang_shift_bulan(bulan)
    form = CatatanDrafForm(request.POST)
    if form.is_valid() and not form.instance.beririsan(*rentang):
        form.add_error(None, "Periode ini tidak beririsan dengan shift bulan yang dipilih.")
    if form.errors:
        return JsonResponse({"kesalahan": form.errors.get_json_data()}, status=422)

    nilai = {k: form.cleaned_data[k] for k in ("personel", "jenis", "mulai", "selesai", "sehari_penuh", "keterangan")}
    try:
        with transaction.atomic():
            entri = Ketidakhadiran.objects.filter(dibatalkan=False, **nilai).first()
            if entri is None:
                entri, _ = Ketidakhadiran.objects.get_or_create(
                    aksi_pencatatan=form.cleaned_data["tindakan_absen"], defaults=nilai)
            if not entri.beririsan(*rentang) or any(getattr(entri, k) != v for k, v in nilai.items()):
                return JsonResponse({"pesan": "Catatan dari pengiriman ini sudah berubah. Tinjau di menu Ketidakhadiran."}, status=409)
            return hasil(request, bulan, "Catatan tersimpan dan dipilih.", id=entri.pk, tindakan_berikutnya=str(uuid4()))
    except OperationalError as exc:
        return database_sibuk(exc)


@staff_member_required
@permission_required("personel.change_ketidakhadiran", raise_exception=True)
@require_POST
def batalkan_absen_draf(request, pk):
    pilihan = BulanForm(request.POST)
    if not pilihan.is_valid():
        return JsonResponse({"pesan": "Bulan tujuan tidak valid."}, status=400)
    bulan = pilihan.cleaned_data["bulan"]
    try:
        with transaction.atomic():
            entri = Ketidakhadiran.objects.select_related("personel").filter(pk=pk).first()
            if entri is None or tanda_catatan(entri) != request.POST.get("tanda"):
                return JsonResponse({"pesan": "Catatan telah berubah. Muat ulang halaman dan tinjau periodenya."}, status=409)
            if not entri.dibatalkan:
                if not entri.beririsan(*rentang_shift_bulan(bulan)):
                    return JsonResponse({"pesan": "Catatan berada di luar rentang shift bulan ini."}, status=409)
                entri.dibatalkan = True
                entri.save(update_fields=["dibatalkan"])
            pesan = f"Pengecualian {entri.personel.nama} dibatalkan untuk seluruh periode catatan."
            lain = entri.personel.ketidakhadiran.filter(periode_beririsan(entri.mulai, entri.selesai))
            if lain:
                pesan += " Personel masih berhalangan pada periode berikut: " + "; ".join(label_catatan(a) for a in lain) + "."
            return hasil(request, bulan, pesan)
    except OperationalError as exc:
        return database_sibuk(exc)
