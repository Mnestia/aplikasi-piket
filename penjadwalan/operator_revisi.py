from hashlib import sha256
import json

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.core import signing
from django.db import OperationalError, transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import format_html_join
from django.views.decorators.http import require_http_methods

from personel.models import Ketidakhadiran
from .models import Shift
from .penggantian import shift_terdampak, siapkan, simpan_revisi


def sidik_pratinjau(baris):
    isi = [(b["shift"].pk, b["sebelum"], b["sesudah"]) for b in baris]
    return sha256(json.dumps(isi, sort_keys=True).encode()).hexdigest()


@staff_member_required
@permission_required("penjadwalan.add_revisipetugas", raise_exception=True)
@require_http_methods(["GET", "POST"])
def ganti(request, pk, orang=None):
    konteks = {}
    try:
        with transaction.atomic():
            absen = None
            if orang is None:
                absen = get_object_or_404(Ketidakhadiran.objects.select_related("personel"), pk=pk)
                orang = absen.personel_id
                daftar = shift_terdampak(absen)
                konteks["absen"] = absen
                konteks["alasan"] = absen.get_jenis_display()
            else:
                daftar = [get_object_or_404(Shift.objects.select_related("versi"), pk=pk)]
                konteks["asal"] = daftar[0].versi
            bulan, baris = siapkan(daftar, orang)
            konteks.update(baris=baris, bisa=bool(baris) and all(k["pilihan"] for b in baris for k in b["kursi"]))
            if request.method == "POST":
                konfirmasi = request.POST.get("konfirmasi")
                if konfirmasi:
                    data = signing.loads(konfirmasi, salt="revisi-petugas", max_age=3600)
                    if data["akun"] != request.user.pk or data["url"] != request.path:
                        raise signing.BadSignature
                    pilihan, alasan = data["pilihan"], data["alasan"]
                else:
                    pilihan = {k: v for k, v in request.POST.items() if k.startswith("ganti_")}
                    alasan = request.POST.get("alasan", "").strip()
                konteks["alasan"] = alasan
                if not alasan or len(alasan) > 200:
                    raise ValueError("Isi alasan penggantian antara 1 dan 200 karakter.")
                if not baris or pilihan.keys() != {k["kunci"] for b in baris for k in b["kursi"]}:
                    raise ValueError("Daftar penugasan terdampak berubah. Tinjau kembali seluruh shift.")
                for b in baris:
                    bulan[b["shift"].versi_id].terapkan(b, pilihan, alasan)
                sidik = sidik_pratinjau(baris)
                if konfirmasi:
                    if sidik != data["sidik"]:
                        raise ValueError("Rincian petugas berubah sejak pratinjau. Tinjau kembali sebelum menyimpan.")
                    hasil = simpan_revisi(bulan, alasan, request.user, absen)
                    tautan = format_html_join(", ", '<a href="{}">{} v{}</a>',
                                              ((reverse("detail_jadwal", args=[v.pk]), v.periode.strftime("%Y-%m"),
                                                v.versi) for v in hasil))
                    messages.success(request, "Draf revisi tersimpan. Periksa dan catat pengesahan tiap bulan.")
                    messages.info(request, tautan)
                    return redirect("detail_jadwal", pk=hasil[0].pk)
                for kelompok in bulan.values():
                    kelompok.periksa()
                konteks["konfirmasi"] = signing.dumps({"pilihan": pilihan, "alasan": alasan, "sidik": sidik,
                                                       "akun": request.user.pk, "url": request.path}, salt="revisi-petugas")
    except signing.BadSignature:
        return HttpResponseBadRequest("Pratinjau tidak valid atau kedaluwarsa. Buka kembali formulir penggantian.")
    except ValueError as exc:
        konteks["galat"] = str(exc)
    except OperationalError as exc:
        if "locked" not in str(exc).lower():
            raise
        konteks["galat"] = "Database sedang memproses tindakan lain. Buka kembali formulir dan tinjau versi terbaru."
    return render(request, "jadwal/ganti.html", konteks)
