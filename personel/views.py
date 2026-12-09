from datetime import datetime, timedelta

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.exceptions import PermissionDenied
from django.db.models import Case, CharField, Exists, OuterRef, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from penjadwalan.models import PengaturanPiket, Shift
from .forms import PersonelForm, TanggalShiftForm
from .ketersediaan import WIB, tersedia_untuk_shift
from .models import Ketidakhadiran, Pangkat, Personel


@staff_member_required
def daftar_personel(request):
    acuan = timezone.now()
    absen = Ketidakhadiran.objects.filter(personel=OuterRef("pk"), mulai__lte=acuan, dibatalkan=False).filter(
        Q(selesai__isnull=True) | Q(selesai__gt=acuan)
    )
    baris = Personel.objects.select_related("pangkat").annotate(
        status=Case(
            When(pindah_mulai__lte=timezone.localdate(acuan), then=Value("Pindah tugas")),
            When(Exists(absen), then=Value("Berhalangan")),
            default=Value("Tersedia"), output_field=CharField(),
        )
    )
    cari = request.GET.get("q", "").strip()
    pilihan = ["Tersedia", "Berhalangan", "Pindah tugas"]
    status = request.GET.get("status", "")
    if cari:
        baris = baris.filter(Q(nama__icontains=cari) | Q(nip_nrp__icontains=cari))
    if status in pilihan:
        baris = baris.filter(status=status)
    return render(request, "personel/daftar.html", {
        "baris": baris, "cari": cari, "status": status, "pilihan": pilihan, "acuan": acuan,
    })


@staff_member_required
def daftar_pangkat(request):
    return render(request, "personel/pangkat.html", {"baris": Pangkat.objects.all()})


@staff_member_required
def daftar_ketidakhadiran(request):
    baris = list(Ketidakhadiran.objects.select_related("personel"))
    per_orang = {}
    for a in baris:
        a.bentrok = []
        per_orang.setdefault(a.personel_id, []).append(a)
    resmi = Shift.objects.filter(versi__status="resmi").filter(
        Q(berlaku_pa_id__in=per_orang) | Q(berlaku_anggota_id__in=per_orang)
    ).values_list("tanggal", "versi__jam", "versi_id", "berlaku_pa_id", "berlaku_anggota_id")
    for tanggal, jam, versi, pa, anggota in resmi:
        mulai = datetime.combine(tanggal, jam, WIB)
        selesai = mulai + timedelta(days=1)
        for i in (pa, anggota):
            for a in per_orang.get(i, ()):
                if a.beririsan(mulai, selesai):
                    a.bentrok.append((tanggal, versi))
    return render(request, "personel/ketidakhadiran.html", {"baris": baris})


def cek_shift(request, personel):
    tanggal_form = TanggalShiftForm(request.GET or {"tanggal": timezone.localdate()})
    hasil = {"tanggal_form": tanggal_form}
    if tanggal_form.is_valid():
        tanggal = tanggal_form.cleaned_data["tanggal"]
        jam = PengaturanPiket.objects.get(pk=1).jam_serah_terima
        mulai = datetime.combine(tanggal, jam, WIB)
        try:
            selesai = mulai + timedelta(days=1)
        except OverflowError:
            tanggal_form.add_error("tanggal", "Tanggal selesai shift berada di luar rentang.")
        else:
            hasil.update(mulai=mulai, selesai=selesai, tersedia=tersedia_untuk_shift(personel, mulai, selesai))
    return hasil


@staff_member_required
def form_operator(request, form_class, tujuan, pk=None):
    model = form_class._meta.model
    if model is Ketidakhadiran:
        izin = "personel.add_ketidakhadiran" if pk is None else "personel.change_ketidakhadiran"
        if not request.user.has_perm(izin):
            raise PermissionDenied
    objek = get_object_or_404(model, pk=pk) if pk is not None else None
    form = form_class(request.POST if request.method == "POST" else None, instance=objek)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Perubahan tersimpan.")
        return redirect(tujuan)

    konteks = {"form": form, "tujuan": tujuan, "nama_objek": model._meta.verbose_name, "objek": objek}
    if form_class is PersonelForm and objek and request.method == "GET":
        konteks.update(cek_shift(request, objek))
    return render(request, "personel/form.html", konteks)
