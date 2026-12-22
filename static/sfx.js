/* =====================================================================
   sfx.js - suara. Semua nada dibuat langsung di browser (Web Audio),
   tanpa file mp3. Pakai: SFX.play("tap")
   ===================================================================== */
window.SFX = (function () {
  let on = true, ctx = null, out = null, intro = null;
  try { on = localStorage.getItem("pq-sound") !== "off"; } catch (e) {}

  function audio() {
    if (!ctx) {
      ctx = new (window.AudioContext || window.webkitAudioContext)();
      out = ctx.createGain();
      const echo = ctx.createDelay(1), back = ctx.createGain(), wet = ctx.createGain();
      echo.delayTime.value = 0.23; back.gain.value = 0.2; wet.gain.value = 0.15;
      out.connect(ctx.destination);
      out.connect(echo); echo.connect(back); back.connect(echo); echo.connect(wet); wet.connect(ctx.destination);
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  /* satu nada lembut: frekuensi, mulai (detik), panjang, volume, lama naiknya */
  function tone(to, freq, at, len, vol, attack) {
    const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + at;
    o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    o.connect(g); g.connect(to); o.start(t); o.stop(t + len + 0.05);
  }

  const SOUNDS = {
    tap:   [[660, 0, 0.12, 0.05, 0.012]],
    key:   [[880, 0, 0.05, 0.016, 0.008]],
    add:   [[784, 0, 0.22, 0.05, 0.014]],
    done:  [[659.3, 0, 0.4, 0.055, 0.014], [987.8, 0.11, 0.4, 0.055, 0.014]],
    error: [[311.1, 0, 0.24, 0.06, 0.02]],
    open:  [[587.3, 0, 0.6, 0.05, 0.03], [880, 0.12, 0.6, 0.05, 0.03]],
    intro: [[196, 0, 4.6, 0.035, 1.8], [293.7, 0, 4.6, 0.035, 1.8], [587.3, 1.5, 1.8, 0.04, 0.05], [880, 2, 1.8, 0.04, 0.05]],
  };

  function play(name) {
    if (!on || !SOUNDS[name]) return;
    try {
      const bus = audio().createGain();
      bus.connect(out);
      if (name === "intro") { hush(); intro = bus; }
      SOUNDS[name].forEach((note) => tone(bus, ...note));
    } catch (e) { /* tanpa suara pun halaman tetap jalan */ }
  }
  function hush() {                       // hentikan suara pembuka pelan-pelan
    if (!intro) return;
    intro.gain.setValueAtTime(1, ctx.currentTime);
    intro.gain.linearRampToValueAtTime(0, ctx.currentTime + 0.25);
    intro = null;
  }

  const button = document.getElementById("sound");
  function paint() {
    button.classList.toggle("muted", !on);
    button.setAttribute("aria-label", on ? "Matikan suara" : "Nyalakan suara");
    button.title = on ? "Matikan suara" : "Nyalakan suara";
  }
  if (button) {
    paint();
    button.addEventListener("click", () => {
      on = !on;
      try { localStorage.setItem("pq-sound", on ? "on" : "off"); } catch (e) {}
      if (on) play("tap"); else hush();
      paint();
    });
  }
  return { play, hush };
})();
