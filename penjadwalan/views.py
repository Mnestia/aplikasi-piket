from django.conf import settings
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from markdown import Markdown


@staff_member_required
def aturan_piket(request):
    sumber = settings.BASE_DIR / "docs" / "aturan-piket.md"
    dokumen = Markdown(
        extensions=["toc"],
        extension_configs={"toc": {"toc_depth": "2-2"}},
    )
    # Hanya dokumen yang ditinjau di Git menjadi sumber HTML pedoman ini.
    aturan = dokumen.convert(sumber.read_text(encoding="utf-8"))
    return render(request, "aturan_piket.html", {"aturan": aturan, "topik": dokumen.toc_tokens})
