const bilah = document.querySelector(".bilah");
let tombolTerbuka = null;

function tutupPanel() {
  if (tombolTerbuka) {
    tombolTerbuka.setAttribute("aria-expanded", "false");
    tombolTerbuka = null;
  }
}

function tutupJikaDiLuar(event) {
  if (!tombolTerbuka || tombolTerbuka.contains(event.target)) return;
  const panel = document.getElementById(tombolTerbuka.getAttribute("aria-controls"));
  if (!panel.contains(event.target)) tutupPanel();
}

bilah.querySelectorAll("button[aria-controls]").forEach((tombol) => {
  tombol.addEventListener("click", () => {
    const sudahTerbuka = tombol === tombolTerbuka;
    tutupPanel();
    if (!sudahTerbuka) {
      tombol.setAttribute("aria-expanded", "true");
      tombolTerbuka = tombol;
    }
  });
});

document.addEventListener("click", tutupJikaDiLuar);
document.addEventListener("focusin", tutupJikaDiLuar);
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && tombolTerbuka) {
    const tombol = tombolTerbuka;
    tutupPanel();
    tombol.focus();
  }
});
window.addEventListener("resize", () => {
  if (tombolTerbuka && !tombolTerbuka.getClientRects().length) tutupPanel();
});
window.addEventListener("pageshow", tutupPanel);
