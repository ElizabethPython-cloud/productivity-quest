/* =====================================================================
   login.js - pembuka, pindah Masuk/Daftar, lihat password, cek username.
   ===================================================================== */
(function () {
  const $ = (id) => document.getElementById(id);
  const root = document.documentElement, login = $("login"), intro = $("intro");
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let timer;

  /* ---------- pembuka ---------- */
  function endIntro() {
    clearTimeout(timer);
    intro.hidden = true;
    login.inert = false;
  }
  function playIntro() {
    root.classList.remove("closed");
    try { sessionStorage.setItem("pq-opened", "1"); } catch (e) {}
    if (calm) { SFX.play("open"); endIntro(); return; }
    login.inert = true;
    intro.hidden = false;
    SFX.play("intro");
    timer = setTimeout(endIntro, 4850);
  }
  if (root.classList.contains("closed")) { login.inert = true; $("enter").focus(); }
  $("enter").addEventListener("click", playIntro);
  $("replay").addEventListener("click", playIntro);
  $("skip-intro").addEventListener("click", () => { SFX.hush(); endIntro(); });
  if (document.querySelector(".alert")) SFX.play("error");

  /* ---------- pindah Masuk / Daftar tanpa memuat ulang ---------- */
  document.querySelectorAll("[data-tab]").forEach((tab) => tab.addEventListener("click", () => {
    const mode = tab.dataset.tab;
    document.querySelectorAll("[data-tab]").forEach((t) => t.setAttribute("aria-pressed", t === tab));
    document.querySelectorAll("[data-form]").forEach((f) => { f.hidden = f.dataset.form !== mode; });
    document.querySelector(".alert")?.remove();
    history.replaceState(null, "", "/" + mode);
  }));

  /* ---------- lihat password ---------- */
  document.querySelectorAll(".peek").forEach((button) => button.addEventListener("click", () => {
    const show = button.getAttribute("aria-pressed") !== "true";
    button.setAttribute("aria-pressed", show);
    button.setAttribute("aria-label", show ? "Sembunyikan password" : "Lihat password");
    button.closest("form").querySelectorAll("[name^=password]").forEach((i) => { i.type = show ? "text" : "password"; });
  }));

  /* ---------- cek username ke server saat daftar ---------- */
  const name = document.querySelector("[data-form=daftar] [name=username]"), hint = $("user-hint"), rule = hint.textContent;
  let wait;
  name.addEventListener("input", () => {
    clearTimeout(wait);
    hint.className = "hint"; hint.textContent = rule;
    const typed = name.value;
    if (!typed) return;
    wait = setTimeout(async () => {
      try {
        const answer = await (await fetch("/api/cek-username?u=" + encodeURIComponent(typed))).json();
        if (name.value !== typed) return;             // sudah diketik lagi
        hint.textContent = answer.message;
        hint.className = "hint " + (answer.ok ? "good" : "bad");
      } catch (e) { /* tetap dicek lagi saat tombol Daftar ditekan */ }
    }, 350);
  });
})();
