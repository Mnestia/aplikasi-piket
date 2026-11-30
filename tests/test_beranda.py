from django.contrib.staticfiles import finders
from django.test import SimpleTestCase
from django.urls import reverse


class BerandaTests(SimpleTestCase):
    def test_judul_dan_css_lokal(self):
        halaman = self.client.get(reverse("beranda"))
        self.assertContains(halaman, "<h1>Sistem Penjadwalan Piket Kantor</h1>", html=True)
        self.assertContains(halaman, 'href="/static/css/piket.css"')
        self.assertIsNotNone(finders.find("css/piket.css"))

    def test_daftar_isi_mengarah_ke_sepuluh_bagian(self):
        halaman = self.client.get(reverse("beranda"))
        topik = halaman.context["topik"]
        self.assertEqual(len(topik), 10)
        for bagian in topik:
            with self.subTest(bagian=bagian["name"]):
                self.assertContains(halaman, f'href="#{bagian["id"]}"', count=1)
                self.assertContains(halaman, f'<h3 id="{bagian["id"]}">', count=1)
