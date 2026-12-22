/* =====================================================================
   app.js - dipakai semua halaman: bunyi tombol, jendela System, notifikasi.
   ===================================================================== */
(function () {
  const $ = (id) => document.getElementById(id);

  /* ---------- jendela: data-open="id" membuka, data-close menutup ---------- */
  let before = null;                                  // tombol yang tadi ditekan
  const opened = () => [...document.querySelectorAll(".veil:not([hidden])")].pop();
  function openWindow(id) {
    before = document.activeElement;
    $("toast")?.setAttribute("hidden", "");
    const root = document.documentElement;            // ganti lebar scrollbar supaya halaman tidak bergeser
    root.style.setProperty("--bar", innerWidth - root.clientWidth + "px");
    $(id).hidden = false;
    $(id).querySelector("button, a")?.focus({ preventScroll: true });
    SFX.play("open");
  }
  function closeWindow() {
    const box = opened();
    if (!box) return;
    box.hidden = true;
    before?.focus?.({ preventScroll: true });
    box.dispatchEvent(new Event("closed"));
  }

  /* ---------- notifikasi di atas layar ---------- */
  function showToast(title, text, gain) {
    const toast = $("toast");
    toast.querySelector("b").textContent = title;
    toast.querySelector("span").textContent = text;
    toast.querySelector("em").textContent = gain || "";
    toast.hidden = true; void toast.offsetWidth;      // ulangi animasinya dari awal
    toast.hidden = false;
  }

  function showLevelUp(data) {
    Object.entries(data).forEach(([key, value]) => { document.querySelector(`[data-up="${key}"]`).textContent = value; });
    openWindow("level-up");
  }
  window.App = { openWindow, closeWindow, showToast, showLevelUp };

  /* ---------- klik, ketik, kirim ---------- */
  document.addEventListener("click", (e) => {
    const el = e.target.closest("a, button, label");
    if (!el || el.disabled) return;
    if (el.matches("label") && !el.querySelector("input[type=radio], input[type=checkbox]")) return;
    if (e.target.matches("input[type=radio]")) return;            // sudah berbunyi dari labelnya
    if (el.type !== "submit") SFX.play(el.dataset.sfx || "tap");
    if (el.dataset.open) openWindow(el.dataset.open);
    if (el.hasAttribute("data-close")) closeWindow();
    if (el.tagName === "A" && !e.ctrlKey && !e.metaKey && !e.shiftKey) {     // beri waktu bunyinya terdengar
      e.preventDefault();
      setTimeout(() => { location.href = el.href; }, 140);
    }
  });
  document.addEventListener("input", (e) => { if (e.target.matches("input:not([type=radio]):not([type=checkbox])")) SFX.play("key"); });
  document.addEventListener("keydown", (e) => {
    const box = opened();
    if (!box) return;
    if (e.key === "Escape") closeWindow();
    if (e.key === "Tab") {                            // tombol Tab tetap di dalam jendela
      const items = [...box.querySelectorAll("button, a")], last = items.length - 1, now = items.indexOf(document.activeElement);
      if (e.shiftKey ? now <= 0 : now === last) { e.preventDefault(); items[e.shiftKey ? last : 0].focus(); }
    }
  });
  document.addEventListener("submit", (e) => {
    const form = e.target;
    e.preventDefault();
    if (form.dataset.sending) return;                 // cegah terkirim dua kali
    const title = form.querySelector("#title");
    if (title && !title.value.trim()) { SFX.play("error"); showToast("PERINGATAN", "Tulis nama quest-nya dulu."); title.focus(); return; }
    form.dataset.sending = "1";
    SFX.play(e.submitter?.dataset.sfx || "tap");
    setTimeout(() => form.submit(), 160);
  });
  window.addEventListener("pageshow", () => document.querySelectorAll("form").forEach((f) => delete f.dataset.sending));

  /* jendela yang sudah terbuka sejak halaman dimuat */
  const first = opened();
  if (first) { first.querySelector("button, a")?.focus({ preventScroll: true }); SFX.play("open"); }
})();
