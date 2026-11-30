const sehariPenuh = document.querySelector("#id_sehari_penuh");

function tampilkanBatas() {
  for (const nama of ["tanggal_awal", "tanggal_akhir", "mulai", "selesai"]) {
    const bidang = document.querySelector(`[data-bidang="${nama}"]`);
    const tampil = nama.startsWith("tanggal_") === sehariPenuh.checked;
    bidang.hidden = !tampil;
    bidang.querySelector("input").disabled = !tampil;
  }
}

sehariPenuh.addEventListener("change", tampilkanBatas);
tampilkanBatas();
