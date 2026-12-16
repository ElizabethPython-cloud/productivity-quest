/* =====================================================================
   login.js - interaksi halaman masuk/daftar
   ===================================================================== */
(function () {
  const $ = (s) => document.querySelector(s);
  const body = document.body;
  const theme = () => document.documentElement.getAttribute("data-theme");
  const play = (n) => window.SFX && SFX.play(n);

  /* ---------- kalimat sistem yang diketik ---------- */
  const LINES = {
    dark: { masuk: "[!] Identifikasi diperlukan untuk membuka gerbang.", daftar: "[!] Anda telah memenuhi syarat untuk menjadi Player." },
    light: { masuk: "Angin berbisik, padang menunggumu kembali.", daftar: "Tanam namamu, biarkan ia tumbuh setiap hari." },
  };
  let typing;
  function typeLine() {
    const el = $("#sys-line"), text = LINES[theme()][body.dataset.mode];
    clearInterval(typing); el.textContent = ""; let i = 0;
    typing = setInterval(() => { el.textContent = text.slice(0, ++i); if (i >= text.length) clearInterval(typing); }, 28);
  }

  /* ---------- tab masuk / daftar tanpa pindah halaman ---------- */
  function setMode(mode) {
    if (body.dataset.mode === mode) return;
    body.dataset.mode = mode;
    document.querySelectorAll(".tab").forEach(t => t.classList.toggle("on", t.dataset.tab === mode));
    document.querySelectorAll(".auth-form").forEach(f => {
      f.classList.toggle("show", f.id === "form-" + mode);
      f.style.setProperty("--from", mode === "daftar" ? "30px" : "-30px");
    });
    $("#card-title").textContent = mode === "masuk" ? "IDENTIFIKASI" : "REGISTRASI PLAYER";
    $("#card-title-light").textContent = mode === "masuk" ? "Selamat datang kembali" : "Mulai petualangan";
    document.querySelector(".alert")?.remove();
    history.replaceState(null, "", mode === "masuk" ? "/masuk" : "/daftar");
    typeLine();
    setTimeout(() => $("#form-" + mode + " input")?.focus(), 200);
  }
  document.querySelectorAll(".tab").forEach(t => t.addEventListener("click", () => setMode(t.dataset.tab)));

  /* ---------- bunyi ketik, caps lock ---------- */
  document.querySelectorAll(".auth-form input").forEach(inp => {
    inp.addEventListener("keydown", (e) => {
      if (e.key.length === 1 || e.key === "Backspace") play("key");
      const caps = e.getModifierState && e.getModifierState("CapsLock");
      inp.closest("form").querySelector(".caps").classList.toggle("hidden", !caps || inp.type !== "password");
    });
  });

  /* ---------- lihat password ---------- */
  document.querySelectorAll(".peek").forEach(btn => btn.addEventListener("click", () => {
    const inp = btn.parentElement.querySelector("input");
    inp.type = inp.type === "password" ? "text" : "password";
    btn.classList.toggle("on");
  }));

  /* ---------- cek username langsung ke server ---------- */
  const regUser = $("#reg-user"), userCheck = $("#user-check"), userHint = $("#user-hint");
  let checkTimer;
  regUser?.addEventListener("input", () => {
    regUser.value = regUser.value.toLowerCase().replace(/\s/g, "");
    clearTimeout(checkTimer);
    userCheck.textContent = "…"; userCheck.className = "check";
    checkTimer = setTimeout(async () => {
      if (!regUser.value) { userCheck.textContent = ""; userHint.className = "hint"; userHint.textContent = "3-20 karakter: huruf kecil, angka, atau garis bawah."; return; }
      try {
        const d = await (await fetch("/api/cek-username?u=" + encodeURIComponent(regUser.value))).json();
        userCheck.textContent = d.ok ? "✓" : "✕";
        userCheck.className = "check " + (d.ok ? "ok" : "bad");
        userHint.textContent = d.message; userHint.className = "hint " + (d.ok ? "ok" : "bad");
      } catch (e) { userCheck.textContent = ""; }
    }, 350);
  });

  /* ---------- kekuatan password & kecocokan ---------- */
  const pass = $("#reg-pass"), pass2 = $("#reg-pass2");
  function strength(p) {
    let s = 0;
    if (p.length >= 6) s++;
    if (p.length >= 10) s++;
    if (/[A-Z]/.test(p) && /[a-z]/.test(p)) s++;
    if (/\d/.test(p)) s++;
    if (/[^A-Za-z0-9]/.test(p)) s++;
    return s;
  }
  pass?.addEventListener("input", () => {
    const s = strength(pass.value), bar = $("#strength-bar"), text = $("#strength-text");
    const levels = [["Minimal 6 karakter.", "#ff7a8f"], ["Lemah", "#ff7a8f"], ["Cukup", "#ffc35c"], ["Bagus", "#6cc8ff"], ["Kuat", "#6dffc1"], ["Sangat kuat", "#6dffc1"]];
    bar.style.width = (pass.value ? Math.max(12, s * 20) : 0) + "%";
    bar.style.background = levels[s][1];
    text.textContent = pass.value.length && pass.value.length < 6 ? "Minimal 6 karakter." : levels[s][0];
    matchCheck();
  });
  function matchCheck() {
    const c = $("#pass-check");
    if (!pass2.value) { c.textContent = ""; return; }
    const ok = pass2.value === pass.value;
    c.textContent = ok ? "✓" : "✕"; c.className = "check " + (ok ? "ok" : "bad");
  }
  pass2?.addEventListener("input", matchCheck);

  /* ---------- kartu ikut miring mengikuti kursor ---------- */
  const card = $("#card");
  document.addEventListener("pointermove", (e) => {
    const r = card.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
    if (Math.abs(x) > 1.2 || Math.abs(y) > 1.2) { card.style.transform = ""; return; }
    card.style.transform = `rotateY(${x * 8}deg) rotateX(${-y * 6}deg)`;
  });
  document.addEventListener("pointerleave", () => { card.style.transform = ""; });

  /* ---------- jejak kursor: kelopak (terang) / percikan (gelap) ---------- */
  const cv = $("#trail"), g = cv.getContext("2d");
  let bits = [];
  const fit = () => { cv.width = innerWidth * devicePixelRatio; cv.height = innerHeight * devicePixelRatio; g.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0); };
  fit(); addEventListener("resize", fit);
  let lastSpawn = 0;
  document.addEventListener("pointermove", (e) => {
    const now = performance.now();
    if (now - lastSpawn < 30) return;
    lastSpawn = now;
    bits.push({ x: e.clientX, y: e.clientY, vx: (Math.random() - 0.3) * 1.2 + (theme() === "light" ? 1.2 : 0), vy: theme() === "light" ? Math.random() * 0.8 + 0.2 : -Math.random() * 1.2,
                life: 1, r: Math.random() * 3 + 2, rot: Math.random() * 6, hue: Math.random() });
    if (bits.length > 80) bits.shift();
  });
  (function loop() {
    g.clearRect(0, 0, innerWidth, innerHeight);
    const light = theme() === "light";
    bits.forEach(b => {
      b.x += b.vx; b.y += b.vy; b.life -= 0.018; b.rot += 0.08;
      if (b.life <= 0) return;
      g.save(); g.globalAlpha = b.life; g.translate(b.x, b.y); g.rotate(b.rot);
      if (light) {
        g.fillStyle = b.hue < 0.5 ? "#ffc6d6" : (b.hue < 0.8 ? "#fff3c4" : "#ffffff");
        g.beginPath(); g.ellipse(0, 0, b.r * 1.4, b.r * 0.8, 0, 0, Math.PI * 2); g.fill();
      } else {
        g.shadowBlur = 12; g.shadowColor = b.hue < 0.5 ? "#6cc8ff" : "#c49bff";
        g.fillStyle = "#fff"; g.fillRect(-b.r / 3, -b.r, b.r / 1.5, b.r * 2); g.fillRect(-b.r, -b.r / 3, b.r * 2, b.r / 1.5);
      }
      g.restore();
    });
    bits = bits.filter(b => b.life > 0);
    requestAnimationFrame(loop);
  })();

  /* ---------- animasi saat tombol masuk/daftar ditekan ---------- */
  document.querySelectorAll(".auth-form").forEach(f => f.addEventListener("submit", () => {
    setTimeout(() => body.classList.add("opening"), 120);
  }));

  typeLine();
  const observer = new MutationObserver(typeLine);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
})();
