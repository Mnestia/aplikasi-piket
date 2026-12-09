import re
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.staticfiles import finders
from django.test import Client, TestCase, override_settings
from django.urls import reverse


class AksesOperatorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.sandi = token_urlsafe()
        cls.staf = get_user_model().objects.create_user("operator-uji", password=cls.sandi, is_staff=True)

    def masuk(self, **tujuan):
        return self.client.post(reverse("login"), {"username": self.staf.username, "password": self.sandi, **tujuan})

    def test_halaman_awal_dan_dashboard(self):
        halaman = self.client.get("/")
        self.assertContains(halaman, "<h1 id=\"judul-masuk\">Masuk ke akun admin</h1>", html=True)
        self.assertNotContains(halaman, 'aria-label="Menu utama"')
        self.assertNotContains(halaman, "Mode simulasi")
        self.assertContains(halaman, 'autocomplete="username"')
        self.assertContains(halaman, 'autocomplete="current-password"')
        self.assertContains(halaman, 'href="/static/css/masuk.css"')
        self.assertIsNotNone(finders.find("css/masuk.css"))
        self.assertNotContains(halaman, 'href="/static/css/piket.css"')
        self.assertRedirects(self.masuk(), reverse("dashboard"))
        for alamat in ("/", reverse("login"), reverse("admin:login")):
            self.assertRedirects(self.client.get(alamat, {"next": "/jadwal/"}), reverse("dashboard"))
        dashboard = self.client.get(reverse("dashboard"))
        self.assertContains(dashboard, 'class="nama" href="/dashboard/"')
        self.assertContains(dashboard, reverse("aturan_piket"))
        self.assertContains(dashboard, reverse("admin:index"))

    def test_menu_menandai_halaman_dan_bagian_formulir(self):
        self.staf.user_permissions.add(Permission.objects.get(codename="add_ketidakhadiran"))
        self.client.force_login(self.staf)
        for rute, menu in [
            ("dashboard", "dashboard"), ("jadwal_bulanan", "jadwal_bulanan"),
            ("personel_tambah", "personel"), ("pangkat", "pangkat"),
            ("ketidakhadiran_tambah", "ketidakhadiran"), ("aturan_piket", "aturan_piket"),
        ]:
            with self.subTest(rute=rute):
                halaman = self.client.get(reverse(rute))
                jenis = "page" if rute == menu else "location"
                self.assertContains(halaman, f'href="{reverse(menu)}" aria-current="{jenis}"')
                self.assertContains(halaman, "aria-current=", count=1)
                if menu in ("personel", "pangkat"):
                    self.assertContains(halaman, 'class="kelompok-personel bagian-aktif"')

    def test_pratinjau_header_hanya_untuk_operator_simulasi(self):
        self.client.force_login(self.staf)
        for simulasi in (False, True):
            with self.settings(MODE_SIMULASI=simulasi):
                for rute in ("dashboard", "jadwal_bulanan", "personel"):
                    with self.subTest(simulasi=simulasi, rute=rute):
                        halaman = self.client.get(reverse(rute))
                        periksa = self.assertContains if simulasi else self.assertNotContains
                        for isi in ("Tampilan header", "A · Saat ini", "B · Lebih ringan",
                                    "/static/css/pratinjau-header.css?v=", "/static/js/pratinjau-header.js?v="):
                            periksa(halaman, isi)
                        if simulasi:
                            self.assertContains(halaman, 'name="tampilan-header" value="a" checked')
        self.client.logout()
        with self.settings(MODE_SIMULASI=True):
            self.assertNotContains(self.client.get(reverse("dashboard"), follow=True), "Tampilan header")

    def test_dashboard_memperbarui_url_aset_yang_isinya_berubah(self):
        self.client.force_login(self.staf)

        def url_header():
            html = self.client.get(reverse("dashboard")).text
            return tuple(re.search(rf'"/static/{nama}\?v=([0-9a-f]+)"', html)[1]
                         for nama in (r"css/piket\.css", r"js/navigasi\.js"))

        with TemporaryDirectory() as folder, self.settings(STATICFILES_DIRS=[Path(folder)]):
            css = Path(folder, "css", "piket.css")
            js = Path(folder, "js", "navigasi.js")
            for berkas in (css, js):
                berkas.parent.mkdir()
                berkas.write_bytes(b"lama")
            awal = url_header()
            self.assertEqual(url_header(), awal)
            css.write_bytes(b"baru")
            sesudah_css = url_header()
            self.assertNotEqual(sesudah_css[0], awal[0])
            self.assertEqual(sesudah_css[1], awal[1])
            js.write_bytes(b"baru")
            sesudah_js = url_header()
            self.assertEqual(sesudah_js[0], sesudah_css[0])
            self.assertNotEqual(sesudah_js[1], sesudah_css[1])

    def test_gagal_dan_akun_bukan_staf(self):
        biasa = get_user_model().objects.create_user("bukan-staf", password=self.sandi)
        for username, password in [(self.staf.username, token_urlsafe()), (biasa.username, self.sandi)]:
            hasil = self.client.post(reverse("login"), {"username": username, "password": password})
            self.assertContains(hasil, "Nama pengguna atau kata sandi salah.")
            self.assertNotIn("_auth_user_id", self.client.session)
            self.assertNotContains(hasil, 'aria-label="Menu utama"')

    def test_login_mengembalikan_tautan_internal_dan_query(self):
        for tujuan in ("/jadwal/?bulan=2027-01", "/admin/"):
            with self.subTest(tujuan=tujuan):
                halaman = self.client.get(tujuan, follow=True)
                self.assertTemplateUsed(halaman, "masuk.html")
                self.assertEqual(halaman.context["next"], tujuan)
                self.assertRedirects(self.masuk(next=halaman.context["next"]), tujuan)
                self.client.logout()

    def test_tujuan_luar_diabaikan_dan_izin_tujuan_tetap_diperiksa(self):
        self.assertRedirects(self.masuk(next="https://example.org/"), reverse("dashboard"))
        self.client.logout()
        terbatas = reverse("ganti_rentang", args=[1])
        halaman = self.client.get(terbatas, follow=True)
        hasil = self.masuk(next=halaman.context["next"])
        self.assertRedirects(hasil, terbatas, target_status_code=403)

    @override_settings(MODE_SIMULASI=True)
    def test_penanda_simulasi_sebelum_login(self):
        self.assertContains(self.client.get("/"), "Mode simulasi")

    def test_keluar_wajib_post_dengan_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.staf)
        halaman = client.get(reverse("dashboard"))
        keluar = reverse("admin:logout")
        self.assertContains(halaman, f'<form method="post" action="{keluar}">')
        self.assertEqual(client.get(keluar).status_code, 405)
        self.assertEqual(client.post(keluar).status_code, 403)
        self.assertIn("_auth_user_id", client.session)
        hasil = client.post(keluar, {"csrfmiddlewaretoken": str(halaman.context["csrf_token"])}, follow=True)
        self.assertTemplateUsed(hasil, "masuk.html")
        self.assertNotIn("_auth_user_id", client.session)
        self.assertTemplateUsed(client.get(reverse("dashboard"), follow=True), "masuk.html")

    def test_daftar_isi_mengarah_ke_sepuluh_bagian(self):
        alamat = reverse("aturan_piket")
        self.assertTemplateUsed(self.client.get(alamat, follow=True), "masuk.html")
        self.client.force_login(self.staf)
        halaman = self.client.get(alamat)
        topik = halaman.context["topik"]
        self.assertEqual(len(topik), 10)
        for bagian in topik:
            with self.subTest(bagian=bagian["name"]):
                self.assertContains(halaman, f'href="#{bagian["id"]}"', count=1)
                self.assertContains(halaman, f'<h2 id="{bagian["id"]}">', count=1)
