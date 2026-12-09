(() => {
  const daftar = document.getElementById("daftar-absen");
  if (!daftar) return;
  const dropdown = document.getElementById("dropdown-absen");
  const cari = document.getElementById("cari-absen");
  const hasil = document.getElementById("hasil-absen");
  const status = document.getElementById("status-absen");
  const batal = document.getElementById("dialog-batalkan");
  const tambah = document.getElementById("dialog-absen");

  // Seluruh hasil pencarian sudah aktif. Memilih hasil membawa fokus ke periode terkait.
  function tampilkanHasil() {
    hasil.replaceChildren();
    const teks = cari.value.trim().toLocaleLowerCase("id");
    for (const baris of daftar.querySelectorAll("li[data-label]")) {
      if (!baris.dataset.label.toLocaleLowerCase("id").includes(teks)) continue;
      const tombol = document.createElement("button");
      tombol.type = "button";
      tombol.textContent = baris.dataset.label;
      tombol.addEventListener("click", () => {
        dropdown.open = false;
        baris.focus();
      });
      hasil.append(tombol);
    }
    if (!hasil.childElementCount) hasil.textContent = "Tidak ada catatan yang cocok.";
  }
  dropdown.addEventListener("toggle", () => {
    if (dropdown.open) { tampilkanHasil(); cari.focus(); }
  });
  cari.addEventListener("input", tampilkanHasil);
  cari.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      hasil.querySelector("button")?.click();
    }
  });

  daftar.addEventListener("click", (event) => {
    const tombol = event.target.closest(".batalkan-absen");
    if (!tombol || !batal) return;
    const baris = tombol.closest("li");
    const form = batal.querySelector("form");
    form.action = tombol.dataset.url;
    form.elements.tanda.value = baris.querySelector("input").value;
    document.getElementById("periode-batal").textContent = baris.dataset.label;
    document.getElementById("edit-periode").href = baris.querySelector("a").href;
    batal.querySelector("[role=alert]").textContent = "";
    batal.showModal();
  });
  document.getElementById("tambah-absen")?.addEventListener("click", () => tambah.showModal());

  for (const dialog of [batal, tambah].filter(Boolean)) {
    const form = dialog.querySelector("form");
    const kirim = form.querySelector("button[type=submit]");
    const kembali = form.querySelector(".kembali");
    const galat = form.querySelector("[role=alert]");
    kembali.addEventListener("click", () => dialog.close());
    dialog.addEventListener("cancel", (event) => { if (kirim.disabled) event.preventDefault(); });
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (kirim.disabled) return;
      kirim.disabled = kembali.disabled = true;
      galat.textContent = "";
      try {
        const respons = await fetch(form.action, {method: "POST", body: new FormData(form)});
        if (respons.redirected || respons.status === 403) throw new Error("Periksa sesi login dan izin pengelolaan ketidakhadiran.");
        if (!respons.headers.get("content-type")?.includes("application/json")) throw new Error("Permintaan gagal. Silakan coba kembali.");
        const data = await respons.json();
        if (!respons.ok) {
          const pesan = [];
          for (const [bidang, daftarGalat] of Object.entries(data.kesalahan || {})) {
            const label = form.elements[bidang]?.labels?.[0]?.textContent || "";
            for (const item of daftarGalat) pesan.push((label + " " + item.message).trim());
          }
          throw new Error(data.pesan || pesan.join(" "));
        }
        daftar.innerHTML = data.daftar;
        cari.value = "";
        dropdown.open = false;
        tampilkanHasil();
        if (dialog === tambah) {
          form.reset();
          form.elements.tindakan_absen.defaultValue = data.tindakan_berikutnya;
          form.elements.sehari_penuh.dispatchEvent(new Event("change"));
        }
        dialog.close();
        if (dialog === batal) dropdown.querySelector("summary").focus();
        status.textContent = data.pesan;
      } catch (error) {
        galat.textContent = error instanceof TypeError ? "Koneksi terputus. Coba kembali." : error.message;
        galat.focus();
      } finally {
        kirim.disabled = kembali.disabled = false;
      }
    });
  }
  document.getElementById("pemilih-absen").hidden = false;
})();
