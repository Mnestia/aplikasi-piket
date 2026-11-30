from django.conf import settings
from django.shortcuts import render
from markdown import Markdown


def beranda(request):
    sumber = settings.BASE_DIR / "docs" / "aturan-piket.md"
    dokumen = Markdown(
        extensions=["toc"],
        extension_configs={"toc": {"baselevel": 2, "toc_depth": "3-3"}},
    )
    # Hanya dokumen yang ditinjau di Git menjadi sumber HTML pedoman ini.
    aturan = dokumen.convert(sumber.read_text(encoding="utf-8"))
    return render(request, "beranda.html", {"aturan": aturan, "topik": dokumen.toc_tokens})
