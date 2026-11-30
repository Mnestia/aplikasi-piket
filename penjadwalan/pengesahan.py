from datetime import datetime

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from laporan.models import CetakanJadwal, PengaturanDokumen
from laporan.pdf import render_pdf
from personel.ketersediaan import WIB, tersedia_untuk_shift
from personel.models import Personel
from .arsip import baca_versi, versi_bulan_lalu
from .data import HARI
from .models import PengaturanPiket, Pengesahan, VersiJadwal
from .validasi import pelanggaran


def masalah_operasional(versi):
    try:
        data, rencana = baca_versi(versi)
    except ValueError as exc:
        return [str(exc)]
    masalah = pelanggaran(data, rencana, arsip=True)
    if masalah:
        return masalah
    if versi.status == "draf" and hasattr(versi, "revisi"):
        aktif = VersiJadwal.objects.filter(periode=versi.periode, status="resmi").first()
        asal = versi
        while aktif and asal != aktif and hasattr(asal, "revisi"):
            asal = asal.revisi.asal
        if aktif and asal != aktif:
            masalah.append("Versi resmi bulan ini telah berganti. Tinjau penggantian dari versi resmi aktif.")
    lalu = versi_bulan_lalu(versi.periode)
    resmi = lalu.filter(status="resmi").first()
    if resmi and resmi.pk != versi.sebelumnya_id:
        asal = f"v{versi.sebelumnya.versi}" if versi.sebelumnya_id else versi.sumber_histori
        masalah.append(f"Histori {resmi.periode:%Y-%m} pada draf ini memakai {asal}. Versi resmi aktif adalah "
                       f"v{resmi.versi}. Buat draf baru dengan histori resmi dan periksa kembali.")
    elif not resmi and lalu.exists() and not settings.MODE_SIMULASI:
        masalah.append("Jadwal bulan sebelumnya belum disahkan. Periksa kembali setelah pengesahan bulan tersebut.")
    jam = PengaturanPiket.objects.get(pk=1).jam_serah_terima
    if jam != versi.jam:
        masalah.append(f"Jam serah terima berubah dari {versi.jam:%H.%M} menjadi {jam:%H.%M} WIB.")

    personel = Personel.objects.in_bulk({i for p in rencana.dasar.values() for i in p}
                                       | {i for p in rencana.berlaku.values() for i in p})
    for tanggal, berlaku in rencana.berlaku.items():
        mulai = datetime.combine(tanggal, versi.jam, WIB)
        for i in berlaku:
            if not tersedia_untuk_shift(personel[i], mulai, mulai + HARI):
                masalah.append(f"{tanggal}: {data.orang[i]['nama_personel']} ({data.orang[i]['nip_nrp']}) "
                               "berhalangan pada rentang shift berlaku.")
        wajib = tanggal in data.histori.lintas or tanggal in rencana.kewajiban
        if wajib:
            for i in set(rencana.dasar[tanggal]) - set(berlaku):
                if tersedia_untuk_shift(personel[i], mulai, mulai + HARI):
                    masalah.append(f"{tanggal}: {data.orang[i]['nama_personel']} sudah tersedia untuk Kamis wajib.")
    return masalah


def rekam_pemeriksaan(versi):
    versi.masalah = masalah_operasional(versi)
    versi.diperiksa = timezone.now()
    versi.save(update_fields=["diperiksa", "masalah"])
    return versi.masalah


@transaction.atomic
def catat_pengesahan(pk, akun, tanggal, referensi, nomor_dokumen="", tanggal_dokumen=None):
    versi = VersiJadwal.objects.select_for_update().get(pk=pk)
    if Pengesahan.objects.filter(versi=versi).exists():
        return "Pengesahan versi ini sudah tercatat."
    if versi.status != "draf" or not versi.diperiksa or versi.masalah:
        return "Jalankan Periksa Draf dan selesaikan semua temuan sebelum mencatat pengesahan."
    if rekam_pemeriksaan(versi):
        return "Pengesahan dibatalkan. Tinjau temuan pemeriksaan terkini."
    VersiJadwal.objects.filter(periode=versi.periode, status="resmi").update(status="arsip")
    pengaturan = PengaturanDokumen.objects.get(pk=1)
    pengesahan = Pengesahan.objects.create(versi=versi, pejabat=pengaturan.pejabat_pengesah, tanggal=tanggal,
                                          referensi=referensi, pencatat=akun, nomor_dokumen=nomor_dokumen,
                                          tanggal_dokumen=tanggal_dokumen)
    CetakanJadwal.objects.create(versi=versi, disahkan=True, pdf=render_pdf(versi, pengaturan, pengesahan))
    versi.status = "resmi"
    versi.save(update_fields=["status"])
    return f"Pengesahan v{versi.versi} tercatat. Versi ini menjadi jadwal resmi aktif."
