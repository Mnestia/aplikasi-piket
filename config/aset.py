from hashlib import sha256
from pathlib import Path

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def aset(nama):
    """Gunakan URL baru saat isi CSS atau JavaScript lokal berubah."""
    url = static(nama)
    berkas = finders.find(nama)
    if not berkas:
        return url
    versi = sha256(Path(berkas).read_bytes()).hexdigest()[:16]
    return f"{url}?v={versi}"
