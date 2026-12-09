(() => {
  const pilihan = document.getElementById("id_pengecualian");
  if (!pilihan) return;
  const terpilih = document.getElementById("absen-terpilih");
  const dropdown = document.getElementById("dropdown-absen");
  const ringkasan = dropdown.querySelector("summary");
  const cari = document.getElementById("cari-absen");
  const hasil = document.getElementById("hasil-absen");
  const status = document.getElementById("status-absen");
  const dialog = document.getElementById("dialog-absen");
  const form = document.getElementById("form-absen");
  const galat = document.getElementById("galat-absen");
  const simpan = form.querySelector('button[type="submit"]');

  function tampilkanHasil() {
    hasil.replaceChildren();
    const teks = cari.value.trim().toLocaleLowerCase("id");
    for (const opsi of pilihan.options) {
      if (opsi.selected || !opsi.text.toLocaleLowerCase("id").includes(teks)) continue;
      const tombol = document.createElement("button");
      tombol.type = "button";
      tombol.textContent = opsi.text;
      tombol.addEventListener("click", () => {
        opsi.selected = true;
        dropdown.open = false;
        cari.value = "";
        tampilkanPilihan();
        status.textContent = "Catatan dipilih.";
        ringkasan.focus();
      });
      hasil.append(tombol);
    }
    if (!hasil.childElementCount) hasil.textContent = "Tidak ada catatan yang cocok untuk dipilih.";
  }

  function tampilkanPilihan() {
    terpilih.replaceChildren();
    for (const opsi of pilihan.selectedOptions) {
      const baris = document.createElement("li");
      const hapus = document.createElement("button");
      hapus.type = "button";
      hapus.textContent = "×";
      hapus.setAttribute("aria-label", "Hapus " + opsi.text + " dari daftar pilihan");
      hapus.addEventListener("click", () => {
        opsi.selected = false;
        tampilkanPilihan();
        status.textContent = "Pilihan dilepas. Catatan ketidakhadiran tetap berlaku.";
        ringkasan.focus();
      });
      baris.append(opsi.text, hapus);
      terpilih.append(baris);
    }
    document.getElementById("pilihan-kosong").hidden = terpilih.childElementCount > 0;
    tampilkanHasil();
  }

  cari.addEventListener("input", tampilkanHasil);
  cari.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      hasil.querySelector("button")?.click();
    }
  });
  dropdown.addEventListener("toggle", () => { if (dropdown.open) cari.focus(); });
  document.getElementById("tambah-absen").addEventListener("click", () => {
    dropdown.open = false;
    status.textContent = "";
    dialog.showModal();
  });
  document.getElementById("tutup-absen").addEventListener("click", () => dialog.close());
  dialog.addEventListener("cancel", (event) => { if (simpan.disabled) event.preventDefault(); });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (simpan.disabled) return;
    simpan.disabled = true;
    document.getElementById("tutup-absen").disabled = true;
    galat.textContent = "";
    try {
      const respons = await fetch(form.action, { method: "POST", body: new FormData(form) });
      if (!respons.headers.get("content-type")?.includes("application/json")) {
        throw new Error("Sesi atau izin pencatatan perlu diperiksa. Buka kembali halaman setelah masuk.");
      }
      const data = await respons.json();
      if (!respons.ok) {
        const pesan = [];
        for (const [bidang, daftar] of Object.entries(data.kesalahan || {})) {
          const label = form.elements[bidang]?.labels?.[0]?.textContent || "";
          for (const item of daftar) pesan.push((label + " " + item.message).trim());
        }
        throw new Error(data.pesan || pesan.join(" "));
      }
      let opsi = Array.from(pilihan.options).find(item => item.value === String(data.id));
      if (!opsi) {
        opsi = new Option(data.label, data.id);
        pilihan.add(opsi);
      }
      opsi.selected = true;
      cari.value = "";
      tampilkanPilihan();
      form.reset();
      form.elements.tindakan_absen.defaultValue = data.tindakan_berikutnya;
      form.elements.sehari_penuh.dispatchEvent(new Event("change"));
      dialog.close();
      status.textContent = "Catatan tersimpan dan dipilih.";
    } catch (error) {
      galat.textContent = error instanceof TypeError ? "Koneksi terputus. Coba simpan kembali." : error.message;
      galat.focus();
    } finally {
      simpan.disabled = false;
      document.getElementById("tutup-absen").disabled = false;
    }
  });

  document.getElementById("pilihan-asli").hidden = true;
  document.getElementById("pemilih-absen").hidden = false;
  tampilkanPilihan();
  window.addEventListener("pageshow", tampilkanPilihan);
})();
