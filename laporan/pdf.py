from io import BytesIO
from xml.sax.saxutils import escape

from django.contrib.admin.views.decorators import staff_member_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.formats import date_format
from django.views.decorators.http import require_GET
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from penjadwalan.models import VersiJadwal
from .models import CetakanJadwal, PengaturanDokumen


def render_pdf(versi, sah):
    tujuan = BytesIO()
    judul = PengaturanDokumen.objects.get(pk=1).judul
    periode = date_format(versi.periode, "F Y")
    edisi = "DISAHKAN" if sah else "DRAF"
    doc = SimpleDocTemplate(tujuan, pagesize=A4, title=f"{judul} - {periode} v{versi.versi} - {edisi}",
                            leftMargin=16*mm, rightMargin=16*mm, topMargin=17*mm, bottomMargin=17*mm)
    teks = ParagraphStyle("Isi", fontSize=9, leading=12)
    halaman = [Paragraph(escape(judul), ParagraphStyle("Judul", fontName="Helvetica-Bold", fontSize=18, leading=22)),
               Paragraph(f"{periode} · v{versi.versi} · {edisi}", teks),
               Paragraph(f"Shift berlangsung pukul {versi.jam:%H.%M} WIB sampai jam yang sama keesokan hari.", teks)]
    if sah:
        p = versi.pengesahan
        halaman.append(Paragraph(f"Disahkan oleh {escape(p.pejabat)}, {date_format(p.tanggal, 'j F Y')}. "
                                 + (f"Referensi {escape(p.referensi)}." if p.referensi else ""), teks))
    halaman.append(Spacer(1, 4*mm))
    baris = [["Hari / tanggal", "PA Jaga", "Anggota", "Keterangan"]]
    for s in versi.shift.all():
        orang = s.snapshot_berlaku or versi.personel
        sel = [Paragraph(date_format(s.tanggal, "l, j M"), teks)]
        for i in [s.berlaku_pa_id, s.berlaku_anggota_id]:
            p = orang[str(i)]
            sel.append(Paragraph(f"<b>{escape(p['nama_personel'])}</b><br/>{escape(p['nama'])} · "
                                 f"{escape(p['kelompok'])}<br/>{escape(p['nip_nrp'])}", teks))
        sel.append(Paragraph(escape(s.alasan), teks))
        baris.append(sel)
    lebar = doc.width - 12
    tabel = Table(baris, colWidths=[lebar * n for n in (.18, .28, .28, .26)], repeatRows=1,
                  style=TableStyle([
                      ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6eee7")),
                      ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                      ("VALIGN", (0, 0), (-1, -1), "TOP"),
                      ("LINEBELOW", (0, 0), (-1, -1), .4, colors.HexColor("#c5d1cb")),
                  ]))
    halaman.append(tabel)

    def kaki(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(16*mm, 10*mm, f"{periode} · v{versi.versi} · {edisi}")
        canvas.drawRightString(A4[0]-16*mm, 10*mm, f"Halaman {doc.page}")

    doc.build(halaman, onFirstPage=kaki, onLaterPages=kaki)
    return tujuan.getvalue()


@staff_member_required
@require_GET
def unduh(request, pk, edisi):
    v = get_object_or_404(VersiJadwal, pk=pk)
    sah = edisi == "disahkan"
    if edisi not in ("draf", "disahkan") or (sah and not hasattr(v, "pengesahan")):
        raise Http404
    cetakan, _ = CetakanJadwal.objects.get_or_create(
        versi=v, disahkan=sah, defaults={"pdf": lambda: render_pdf(v, sah)})
    nama = f"piket-{v.periode:%Y-%m}-v{v.versi}-{edisi}.pdf"
    return HttpResponse(bytes(cetakan.pdf), content_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{nama}"', "Cache-Control": "private"})
