const formulir = document.getElementById("form-draf");
if (formulir) {
  const tombol = formulir.querySelector('button[type="submit"]');
  const status = document.getElementById("proses-draf");
  const unggah = document.getElementById("unggah-histori");
  if (unggah) {
    const { sumber, berkas } = formulir.elements;
    const tampilkanBerkas = () => {
      unggah.hidden = sumber.value !== "ringkasan";
      berkas.disabled = unggah.hidden;
    };
    sumber.addEventListener("change", tampilkanBerkas);
    window.addEventListener("pageshow", tampilkanBerkas);
    tampilkanBerkas();
  }
  formulir.addEventListener("submit", (event) => {
    if (tombol.disabled) {
      event.preventDefault();
      return;
    }
    tombol.disabled = true;
    status.textContent = "Sedang menyusun jadwal…";
  });
  window.addEventListener("pageshow", () => {
    tombol.disabled = false;
    status.textContent = "";
  });
}
