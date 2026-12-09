from datetime import datetime
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import permission_required
from django.core import signing
from django.db import OperationalError, transaction
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.timezone import now
from django.views.decorators.http import require_GET, require_POST

from laporan.models import CetakanJadwal, PengaturanDokumen
from personel.ketersediaan import WIB
from personel.models import Ketidakhadiran
from .arsip import baca_versi, buat_versi, versi_bulan_lalu
from .data import HARI, rentang_shift_bulan
from .forms import BulanForm, CatatanDrafForm, DrafForm, PengesahanForm, PilihanKetidakhadiran
from .models import HariLibur, PengaturanPiket, VersiJadwal
from .pengesahan import catat_pengesahan, masalah_operasional, rekam_pemeriksaan
from .penggantian import sumber_revisi
from .ringkasan import beban_personel
from .solver import TidakAdaSolusi, WaktuHabis

SALT = "penjadwalan.buat-draf"


@staff_member_required
@require_GET
def dashboard(request):
    sekarang = timezone.localtime(now(), WIB)
    jam = PengaturanPiket.objects.get(pk=1).jam_serah_terima
    tanggal = sekarang.date() if sekarang.time() >= jam else sekarang.date() - HARI
    giliran, peringatan = [], {}
    for d in [tanggal, tanggal + HARI]:
        versi = VersiJadwal.objects.filter(periode=d.replace(day=1))
        resmi = versi.filter(status="resmi").first()
        mulai = datetime.combine(d, jam, WIB)
        item = {"mulai": mulai, "selesai": mulai + HARI, "resmi": resmi,
                "draf": versi.filter(status="draf").order_by("-versi").first()}
        if resmi:
            shift = resmi.shift.get(tanggal=d)
            orang = shift.snapshot_berlaku or resmi.personel
            item.update(pa=orang[str(shift.berlaku_pa_id)], anggota=orang[str(shift.berlaku_anggota_id)])
            if resmi.pk not in peringatan:
                peringatan[resmi.pk] = masalah_operasional(resmi)
        giliran.append(item)
    return render(request, "jadwal/dashboard.html", {"giliran": giliran, "peringatan": peringatan, "sekarang": sekarang})


def konteks_bulan(request, bulan, pilihan):
    versi = list(VersiJadwal.objects.filter(periode=bulan).order_by("-versi"))
    riwayat = versi_bulan_lalu(bulan)
    resmi = riwayat.filter(status="resmi").first()
    bulan_awal = not resmi and not riwayat.exists()
    draf_simulasi = riwayat.filter(status="draf", revisi__isnull=True) if settings.MODE_SIMULASI and not resmi else ()
    tanda = signing.dumps([str(uuid4()), request.user.pk, bulan.isoformat(), versi[0].versi if versi else 0,
                           resmi.pk if resmi else None], salt=SALT)
    return {
        "bulan": bulan, "pilihan": pilihan, "versi": versi, "riwayat": riwayat, "bulan_lalu": bulan - HARI,
        "sumber_resmi": resmi, "siap": bool(resmi or bulan_awal or draf_simulasi),
        "form": DrafForm(request.POST if request.method == "POST" else None, request.FILES or None,
                         bulan=bulan, resmi=resmi, bulan_awal=bulan_awal, draf_simulasi=draf_simulasi, initial={"tindakan": tanda}),
        "form_absen": CatatanDrafForm(),
        "periode_lain": VersiJadwal.objects.order_by("-periode").values_list("periode", flat=True).distinct(),
    }


@staff_member_required
@require_GET
def bulanan(request):
    pilihan = BulanForm(request.GET or {"bulan": timezone.localdate().strftime("%Y-%m")})
    if not pilihan.is_valid():
        return render(request, "jadwal/bulanan.html", {"pilihan": pilihan}, status=400)
    return render(request, "jadwal/bulanan.html", konteks_bulan(request, pilihan.cleaned_data["bulan"], pilihan))


@staff_member_required
@permission_required("penjadwalan.add_versijadwal", raise_exception=True)
@require_POST
def catat_absen_draf(request):
    pilihan = BulanForm(request.POST)
    if not pilihan.is_valid():
        return JsonResponse({"pesan": "Bulan tujuan tidak valid. Buka kembali Jadwal Bulanan."}, status=400)
    rentang = rentang_shift_bulan(pilihan.cleaned_data["bulan"])
    form = CatatanDrafForm(request.POST)
    if form.is_valid() and not form.instance.beririsan(*rentang):
        form.add_error(None, "Periode ini tidak beririsan dengan shift bulan yang dipilih.")
    if form.errors:
        return JsonResponse({"kesalahan": form.errors.get_json_data()}, status=422)

    nilai = {k: form.cleaned_data[k] for k in ("personel", "jenis", "mulai", "selesai", "sehari_penuh", "keterangan")}
    entri = Ketidakhadiran.objects.filter(dibatalkan=False, **nilai).first()
    if entri is None:
        entri, _ = Ketidakhadiran.objects.get_or_create(aksi_pencatatan=form.cleaned_data["tindakan_absen"], defaults=nilai)
    if not entri.beririsan(*rentang) or any(getattr(entri, k) != v for k, v in nilai.items()):
        return JsonResponse({"pesan": "Catatan dari pengiriman ini sudah berubah. Tinjau di menu Ketidakhadiran."}, status=409)
    return JsonResponse({"id": entri.pk, "label": PilihanKetidakhadiran.label_from_instance(entri),
                         "tindakan_berikutnya": str(uuid4())})


@staff_member_required
@permission_required("penjadwalan.add_versijadwal", raise_exception=True)
@require_POST
def buat(request):
    try:
        aksi, akun, tanggal, terakhir, induk = signing.loads(request.POST.get("tindakan", ""), salt=SALT)
        if akun != request.user.pk:
            raise signing.BadSignature
    except signing.BadSignature:
        return HttpResponseBadRequest("Formulir penyusunan tidak valid. Buka kembali Jadwal Bulanan.")
    bulan = datetime.fromisoformat(tanggal).date()
    pilihan = BulanForm(initial={"bulan": bulan})
    try:
        with transaction.atomic():
            sudah = VersiJadwal.objects.filter(aksi_pembuatan=aksi).first()
            if sudah:
                return redirect("detail_jadwal", pk=sudah.pk)
            konteks = konteks_bulan(request, bulan, pilihan)
            form = konteks["form"]
            resmi = konteks["sumber_resmi"]
            versi = konteks["versi"]
            if induk != (resmi.pk if resmi else None):
                messages.info(request, "Histori resmi bulan sebelumnya berubah. Tinjau sumber terbaru sebelum membuat draf.")
            elif terakhir != (versi[0].versi if versi else 0):
                messages.info(request, "Daftar versi bulan ini berubah. Tinjau versi terbaru sebelum membuat draf.")
            elif form.is_valid():
                data = form.cleaned_data
                sumber = data.get("sumber", "resmi")
                v = buat_versi(bulan, data["detik"], tanpa=sumber == "kosong", ringkasan=data.get("ringkasan"),
                               histori_draf=int(sumber) if sumber.isdigit() else None,
                               versi_baru=terakhir > 0, aksi=aksi)
                messages.success(request, f"Jadwal sah ditemukan. Draf v{v.versi} siap ditinjau.")
                return redirect("detail_jadwal", pk=v.pk)
            # Pertahankan isian operator saat menampilkan ulang formulir dengan sumber terkini.
            form.data = form.data.copy()
            form.data["tindakan"] = form.initial["tindakan"]
    except TidakAdaSolusi as exc:
        form.add_error(None, f"Terbukti tidak ada solusi. {exc}")
    except WaktuHabis as exc:
        form.add_error(None, str(exc))
    except (ValueError, OverflowError) as exc:
        form.add_error(None, str(exc))
    except OperationalError as exc:
        return tangani_sibuk(request, exc, bulan)
    return render(request, "jadwal/bulanan.html", konteks)


def redirect_ke_bulan(bulan):
    return redirect(reverse("jadwal_bulanan", query={"bulan": bulan.strftime("%Y-%m")}))


def tangani_sibuk(request, exc, bulan):
    if "locked" not in str(exc).lower():
        raise exc
    messages.info(request, "Database sedang memproses perubahan lain. Tinjau daftar versi lalu coba lagi bila diperlukan.")
    return redirect_ke_bulan(bulan)


def halaman_detail(request, v, form=None):
    konteks = {"v": v, "pejabat": PengaturanDokumen.objects.get(pk=1).pejabat_pengesah,
               "draf_lama": CetakanJadwal.objects.filter(versi=v, draf_lama=True).exists(),
               "form": form if form is not None else PengesahanForm(initial={"tanggal": timezone.localdate()})}
    try:
        data, r = baca_versi(v)
    except ValueError as exc:
        konteks["galat_arsip"] = str(exc)
    else:
        libur = dict(HariLibur.objects.filter(tanggal__in=r.berlaku).values_list("tanggal", "nama"))
        baris = []
        shift_id = dict(v.shift.values_list("tanggal", "pk"))
        konteks["sumber_revisi"] = sumber_revisi(v.periode)
        perubahan = []
        if hasattr(v, "revisi"):
            asal, lama = baca_versi(v.revisi.asal)
        for d, aktual in sorted(r.berlaku.items()):
            mulai = datetime.combine(d, v.jam, WIB)
            tanda = []
            if d.weekday() in (5, 6):
                tanda.append("Sabtu" if d.weekday() == 5 else "Minggu")
            if d in libur:
                tanda.append("Hari libur · " + libur[d])
            if d in data.histori.lintas:
                tanda.append(f"Kamis bawaan dari {d - 5 * HARI:%d/%m}")
            dasar = r.dasar[d]
            if hasattr(v, "revisi") and lama.berlaku[d] != aktual:
                perubahan.append({"tanggal": d, "sebelum": [lama.orang_berlaku(asal, d)[i] for i in lama.berlaku[d]],
                                  "sesudah": [r.orang_berlaku(data, d)[i] for i in aktual]})
            baris.append({"tanggal": d, "mulai": mulai, "selesai": mulai + HARI, "tanda": tanda,
                          "pk": shift_id[d], "pa_id": aktual[0], "anggota_id": aktual[1],
                          "pa": r.orang_berlaku(data, d)[aktual[0]], "anggota": r.orang_berlaku(data, d)[aktual[1]], "beda": dasar != aktual,
                          "dasar_pa": data.orang[dasar[0]], "dasar_anggota": data.orang[dasar[1]],
                          "alasan": r.alasan.get(d, "")})
        konteks.update(baris=baris, perubahan=perubahan, beban=beban_personel(data, r),
                       pasangan=[(data.orang[a], data.orang[b]) for a, b in sorted(r.pasangan)])
    if v.status == "resmi":
        konteks["peringatan"] = masalah_operasional(v)
    return render(request, "jadwal/detail.html", konteks)


@staff_member_required
@require_GET
def detail(request, pk):
    return halaman_detail(request, get_object_or_404(VersiJadwal, pk=pk))


@staff_member_required
@permission_required("penjadwalan.change_versijadwal", raise_exception=True)
@require_POST
def periksa(request, pk):
    v = get_object_or_404(VersiJadwal, pk=pk)
    try:
        with transaction.atomic():
            v = VersiJadwal.objects.select_for_update().get(pk=pk)
            if v.status == "draf":
                rekam_pemeriksaan(v)
    except OperationalError as exc:
        return tangani_sibuk(request, exc, v.periode)
    return redirect("detail_jadwal", pk=pk)


@staff_member_required
@permission_required("penjadwalan.add_pengesahan", raise_exception=True)
@require_POST
def sahkan(request, pk):
    v = get_object_or_404(VersiJadwal, pk=pk)
    form = PengesahanForm(request.POST)
    if not form.is_valid():
        return halaman_detail(request, v, form)
    try:
        pesan = catat_pengesahan(pk, request.user, **form.cleaned_data)
    except OperationalError as exc:
        return tangani_sibuk(request, exc, v.periode)
    messages.info(request, pesan)
    return redirect("detail_jadwal", pk=pk)
