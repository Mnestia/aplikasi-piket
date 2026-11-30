const pratinjau = document.querySelector(".pratinjau-header");
const pilihanA = pratinjau.querySelector('[value="a"]');
const pilihanB = pratinjau.querySelector('[value="b"]');
const header = document.querySelector(".bilah");
const itemUtama = header.querySelectorAll(".menu-utama > a, .tombol-personel");
const layarRingkas = window.matchMedia("(max-width: 52rem)");
const kunciPratinjau = "piket.simulasi.tampilan-header";

function tampilkanBobot() {
  header.classList.remove("bobot-ringan");
  if (!pilihanB.checked || layarRingkas.matches) return;

  // Pertahankan lebar setiap tombol A meskipun lebar huruf B berbeda.
  for (const item of itemUtama) {
    item.style.setProperty("--lebar-acuan", item.getBoundingClientRect().width + "px");
  }
  header.classList.add("bobot-ringan");
}

function pulihkanPilihan() {
  try {
    const pilihan = sessionStorage.getItem(kunciPratinjau) === "b" ? pilihanB : pilihanA;
    pilihan.checked = true;
  } catch {
    // Sakelar tetap bisa dipakai pada halaman ini saat penyimpanan tab dibatasi.
  }
  tampilkanBobot();
}

pratinjau.addEventListener("change", () => {
  tampilkanBobot();
  try {
    sessionStorage.setItem(kunciPratinjau, pilihanB.checked ? "b" : "a");
  } catch {
    // Pilihan yang sedang tampil tetap berlaku.
  }
});
layarRingkas.addEventListener("change", tampilkanBobot);
window.addEventListener("pageshow", pulihkanPilihan);
pulihkanPilihan();
pratinjau.hidden = false;
