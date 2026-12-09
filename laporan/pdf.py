from datetime import timedelta
from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib.admin.views.decorators import staff_member_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.formats import date_format
from django.views.decorators.http import require_GET
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from penjadwalan.models import VersiJadwal
from .models import CetakanJadwal, JUDUL_JADWAL, PengaturanDokumen


ISI = ParagraphStyle("Isi", fontName="Helvetica", fontSize=9, leading=11)
KOLOM = ParagraphStyle("Kolom", parent=ISI, fontName="Helvetica-Bold", fontSize=8.5, leading=10)
KOP = ParagraphStyle("Kop", parent=ISI, fontName="Helvetica-Bold", alignment=TA_CENTER, leading=12)
JUDUL = ParagraphStyle("Judul", parent=KOP, fontSize=16, leading=20, spaceBefore=8)
TENGAH = ParagraphStyle("Tengah", parent=ISI, alignment=TA_CENTER, leading=12)
GARIS = colors.HexColor("#a8b1b2")


def teks(nilai, gaya=ISI):
    return Paragraph("<br/>".join(escape(s) for s in nilai.splitlines() if s.strip()), gaya)


def tabel_shift(versi, pengaturan, pejabat, lebar, *, draf):
    kepala = ["Nomor", "Nama", "Pangkat/Golongan\ndan NRP/NIP", "Jabatan\nPiket", "Tanggal Piket"]
    if draf:
        kepala.append("Keterangan")
        proporsi = (.075, .255, .20, .105, .23, .135)
        kolom_per_shift = (0, 4, 5)
    else:
        proporsi = (.075, .315, .215, .115, .28)
        kolom_per_shift = (0, 4)
    baris = [[teks(k, KOLOM) for k in kepala]]
    gaya = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6ebec")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    for nomor, s in enumerate(versi.shift.order_by("tanggal"), 1):
        orang = s.snapshot_berlaku or versi.personel
        awal = len(baris)
        akhir_shift = s.tanggal + timedelta(days=1)
        tanggal = f"{date_format(s.tanggal, 'l, j F Y')}\ns.d. {date_format(akhir_shift, 'l, j F Y')}"
        for peran, i in (("PA Jaga", s.berlaku_pa_id), ("Anggota", s.berlaku_anggota_id)):
            p = orang[str(i)]
            identitas = f"{p['nama']}\n{'NIP' if p['kelompok'] == 'PNS' else 'NRP'} {p['nip_nrp']}"
            petugas = [str(nomor), teks(p["nama_personel"]), teks(identitas), teks(peran), teks(tanggal)]
            if draf:
                petugas.append(teks(s.alasan))
            baris.append(petugas)
        for kolom in kolom_per_shift:
            gaya.append(("SPAN", (kolom, awal), (kolom, awal + 1)))
        gaya.append(("NOSPLIT", (0, awal), (-1, awal + 1)))
    gaya.append(("GRID", (0, 0), (-1, len(baris) - 1), .35, GARIS))
    gaya.append(("ALIGN", (0, 1), (0, len(baris) - 1), "CENTER"))

    tanda_tangan = [teks(pejabat, TENGAH), Spacer(1, 14*mm)]
    if pengaturan:
        for nilai in (pengaturan.nama_pejabat, pengaturan.pangkat_pejabat, pengaturan.identitas_pejabat):
            if nilai:
                tanda_tangan.append(teks(nilai, TENGAH))
    blok_pejabat = [""] * len(kepala)
    blok_pejabat[3] = tanda_tangan
    baris.append(blok_pejabat)
    gaya.extend([("SPAN", (3, -1), (-1, -1)), ("TOPPADDING", (0, -1), (-1, -1), 16),
                 ("NOSPLIT", (0, max(1, len(baris) - 3)), (-1, -1))])
    return Table(baris, colWidths=[lebar * f for f in proporsi],
                 repeatRows=1, style=TableStyle(gaya))


def render_pdf(versi, pengaturan, pengesahan=None):
    periode = date_format(versi.periode, "F Y")
    edisi = "RESMI — DISAHKAN" if pengesahan else "DRAF — BELUM DISAHKAN"
    tujuan = BytesIO()
    doc = SimpleDocTemplate(tujuan, pagesize=A4, title=f"{JUDUL_JADWAL} - {periode} v{versi.versi}",
                            leftMargin=10*mm, rightMargin=10*mm, topMargin=12*mm, bottomMargin=16*mm)
    halaman = []
    if pengaturan and pengaturan.kop:
        halaman.append(teks(pengaturan.kop, KOP))
    lampiran = []
    if pengaturan and pengaturan.keterangan:
        lampiran.append(teks(pengaturan.keterangan))
    if pengesahan:
        if pengesahan.nomor_dokumen:
            lampiran.append(teks(f"Nomor dokumen: {pengesahan.nomor_dokumen}"))
        if pengesahan.tanggal_dokumen:
            lampiran.append(teks(f"Tanggal dokumen: {date_format(pengesahan.tanggal_dokumen, 'j F Y')}"))
        if pengesahan.referensi:
            lampiran.append(teks(f"Referensi surat: {pengesahan.referensi}"))
    if lampiran:
        halaman.append(Table([[lampiran]], colWidths=[86*mm], hAlign="RIGHT",
                             style=[("TOPPADDING", (0, 0), (-1, -1), 5)]))
    halaman.append(teks(JUDUL_JADWAL, JUDUL))
    if pengaturan and pengaturan.judul not in (JUDUL_JADWAL, "Jadwal Piket Kantor"):
        halaman.append(teks(pengaturan.judul, TENGAH))
    halaman.extend([teks(f"Bulan {periode}  ·  Versi {versi.versi}", TENGAH), teks(edisi, KOP)])
    if pengesahan:
        halaman.append(teks(f"Disahkan pada {date_format(pengesahan.tanggal, 'j F Y')}", TENGAH))
        if pengaturan is None:
            halaman.append(teks("Kop dan identitas penanda tangan tidak tercatat saat pengesahan versi lama ini."))
    elif hasattr(versi, "revisi"):
        halaman.append(teks("Revisi menunggu pengesahan", TENGAH))
    halaman.append(Spacer(1, 3*mm))
    halaman.append(teks(f"Serah terima pukul {versi.jam:%H.%M} WIB pada tanggal mulai dan selesai."))
    halaman.append(Spacer(1, 2.5*mm))
    pejabat = pengesahan.pejabat if pengesahan else pengaturan.pejabat_pengesah
    halaman.append(tabel_shift(versi, pengaturan, pejabat, doc.width - 12, draf=pengesahan is None))

    def kaki(canvas, dokumen):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(12*mm, 9*mm, f"{periode}  ·  v{versi.versi}  ·  {edisi}")
        canvas.drawRightString(A4[0] - 12*mm, 9*mm, f"Halaman {dokumen.page}")

    doc.build(halaman, onFirstPage=kaki, onLaterPages=kaki)
    return tujuan.getvalue()


@staff_member_required
@require_GET
def unduh(request, pk, edisi):
    v = get_object_or_404(VersiJadwal, pk=pk)
    if edisi == "draf-lama":
        cetakan = get_object_or_404(CetakanJadwal, versi=v, disahkan=False, draf_lama=True)
    elif edisi == "disahkan" and hasattr(v, "pengesahan"):
        # Arsip Tahap 5 memiliki prioritas. Untuk pengesahan lama tanpa arsip,
        # hanya gunakan data yang benar-benar tercatat saat itu.
        cetakan, _ = CetakanJadwal.objects.get_or_create(versi=v, disahkan=True, draf_lama=False,
            defaults={"pdf": lambda: render_pdf(v, None, v.pengesahan)})
    elif edisi == "draf":
        cetakan, _ = CetakanJadwal.objects.get_or_create(versi=v, disahkan=False, draf_lama=False,
            defaults={"pdf": lambda: render_pdf(v, PengaturanDokumen.objects.get(pk=1))})
    else:
        raise Http404
    nama = f"piket-{v.periode:%Y-%m}-v{v.versi}-{edisi}.pdf"
    return HttpResponse(bytes(cetakan.pdf), content_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{nama}"', "Cache-Control": "private"})
