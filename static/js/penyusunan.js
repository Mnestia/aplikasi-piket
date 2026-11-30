const formulir = document.getElementById("form-draf");
if (formulir) {
  const tombol = formulir.querySelector("button");
  const status = document.getElementById("proses-draf");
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
