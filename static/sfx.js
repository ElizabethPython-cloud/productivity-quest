/* =====================================================================
   sfx.js - tema, suara, dan efek interaksi.
   Semua suara dibuat langsung dengan Web Audio (tanpa file mp3):
     tema terang : lonceng angin (wind chime) di hari yang berangin
     tema gelap  : bunyi "sistem" elektronik yang misterius
   ===================================================================== */
(function () {
  const store = {
    get(k, d) { try { return localStorage.getItem(k) ?? d; } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} },
  };
  const root = document.documentElement;
  const theme = () => root.getAttribute("data-theme") || "dark";
  let sfxOn = store.get("pq-sound", "on") !== "off";
  let ambientOn = store.get("pq-ambient", "on") !== "off";
  let ctx = null, master = null;

  function audio() {
    if (!ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
      master = ctx.createGain();
      master.gain.value = 0.9;
      master.connect(ctx.destination);
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  /* ---------- bahan suara ---------- */
  function bell(freq, when = 0, vol = 0.1, len = 1.6) {          // lonceng logam (nada atas tidak harmonis)
    const a = audio(); if (!a) return;
    const t = a.currentTime + when;
    const out = a.createGain();
    out.gain.setValueAtTime(0.0001, t);
    out.gain.exponentialRampToValueAtTime(vol, t + 0.006);
    out.gain.exponentialRampToValueAtTime(0.0001, t + len);
    const pan = a.createStereoPanner ? a.createStereoPanner() : null;
    if (pan) { pan.pan.value = Math.random() * 1.2 - 0.6; out.connect(pan); pan.connect(master); } else out.connect(master);
    [[1, 1], [2.76, 0.32], [5.4, 0.14], [8.93, 0.06]].forEach(([r, amp]) => {
      const o = a.createOscillator(), g = a.createGain();
      o.type = "sine";
      o.frequency.setValueAtTime(freq * r * (1 + (Math.random() - 0.5) * 0.004), t);
      g.gain.setValueAtTime(amp, t);
      g.gain.exponentialRampToValueAtTime(0.0001, t + len / r);
      o.connect(g); g.connect(out); o.start(t); o.stop(t + len);
    });
  }

  function synth(freq, when = 0, len = 0.08, vol = 0.06, type = "square", to = null, cutoff = 2600) {   // bunyi elektronik
    const a = audio(); if (!a) return;
    const t = a.currentTime + when;
    const o = a.createOscillator(), g = a.createGain(), f = a.createBiquadFilter();
    o.type = type;
    o.frequency.setValueAtTime(freq, t);
    if (to) o.frequency.exponentialRampToValueAtTime(to, t + len);
    f.type = "lowpass"; f.frequency.value = cutoff;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.005);
    g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    o.connect(f); f.connect(g); g.connect(master); o.start(t); o.stop(t + len + 0.02);
  }

  function noise(when = 0, len = 0.6, vol = 0.05, from = 400, to = 3000, q = 1.2) {    // desir (angin / whoosh)
    const a = audio(); if (!a) return;
    const t = a.currentTime + when;
    const buf = a.createBuffer(1, Math.floor(a.sampleRate * len), a.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const src = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain();
    src.buffer = buf; f.type = "bandpass"; f.Q.value = q;
    f.frequency.setValueAtTime(from, t); f.frequency.exponentialRampToValueAtTime(to, t + len);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + len * 0.4); g.gain.linearRampToValueAtTime(0.0001, t + len);
    src.connect(f); f.connect(g); g.connect(master); src.start(t);
  }

  const CHIME = [1046.5, 1174.7, 1318.5, 1568, 1760, 2093, 2349.3, 2637];
  const pick = () => CHIME[Math.floor(Math.random() * CHIME.length)];
  function windChime(count = 2, spread = 0.14, vol = 0.07) {
    for (let i = 0; i < count; i++) bell(pick(), i * spread * (0.6 + Math.random() * 0.8), vol * (0.7 + Math.random() * 0.5), 1.8);
  }

  const SOUNDS = {
    light: {
      click:   () => windChime(2, 0.08, 0.06),
      soft:    () => windChime(1, 0, 0.045),
      key:     () => bell(pick() * 2, 0, 0.012, 0.35),
      success: () => { [1046.5, 1318.5, 1568, 2093].forEach((f, i) => bell(f, i * 0.09, 0.08)); },
      coin:    () => { bell(1760, 0, 0.07, 0.6); bell(2637, 0.07, 0.07, 1); },
      reward:  () => windChime(5, 0.1, 0.07),
      levelup: () => { noise(0, 1.2, 0.05, 300, 1200, 0.6); [1046.5, 1318.5, 1568, 2093, 2637].forEach((f, i) => bell(f, 0.1 + i * 0.1, 0.09, 2.2)); },
      gacha:   () => { noise(0, 1, 0.05, 400, 2000, 0.7); windChime(7, 0.11, 0.06); },
      open:    () => { noise(0, 1.1, 0.07, 250, 1500, 0.6); windChime(6, 0.12, 0.07); },
      error:   () => { bell(659, 0, 0.06, 0.9); bell(523, 0.14, 0.06, 1.1); },
      theme:   () => { noise(0, 0.8, 0.05, 300, 1600, 0.7); windChime(4, 0.1, 0.06); },
    },
    dark: {
      click:   () => { synth(1400, 0, 0.035, 0.04, "square", 900); },
      soft:    () => { synth(880, 0, 0.05, 0.035, "sine", 1200); },
      key:     () => { synth(2200 + Math.random() * 600, 0, 0.018, 0.012, "square", null, 4000); },
      success: () => { synth(880, 0, 0.09, 0.05, "sine"); synth(1320, 0.08, 0.16, 0.05, "sine"); synth(220, 0, 0.2, 0.03, "sawtooth", null, 800); },
      coin:    () => { synth(1568, 0, 0.06, 0.04, "triangle"); synth(2093, 0.06, 0.12, 0.04, "triangle"); },
      reward:  () => { [523, 659, 784, 1046].forEach((f, i) => synth(f, i * 0.07, 0.18, 0.045, "sawtooth", null, 1800)); },
      levelup: () => { synth(180, 0, 0.6, 0.06, "sawtooth", 1400, 1600); [523, 659, 784, 1046].forEach(f => synth(f, 0.55, 0.9, 0.035, "sine")); noise(0.5, 0.8, 0.03, 2000, 6000, 2); },
      gacha:   () => { noise(0, 1, 0.04, 300, 6000, 3); synth(110, 0, 1, 0.05, "sawtooth", 880, 1200); },
      open:    () => { noise(0, 0.9, 0.06, 200, 4000, 1.5); synth(90, 0, 0.9, 0.06, "sawtooth", 440, 900); [659, 988].forEach((f, i) => synth(f, 0.5 + i * 0.1, 0.5, 0.04, "sine")); },
      error:   () => { synth(220, 0, 0.18, 0.06, "sawtooth", 110, 1000); synth(160, 0.12, 0.22, 0.05, "square", 90, 700); },
      theme:   () => { synth(140, 0, 0.5, 0.05, "sawtooth", 700, 1200); synth(1760, 0.35, 0.08, 0.03, "square"); },
    },
  };

  function play(name) {
    if (!sfxOn || name === "none") return;
    const set = SOUNDS[theme()];
    (set[name] || set.click)();
  }

  /* ---------- suara latar ---------- */
  let amb = null;
  function startAmbient() {
    stopAmbient();
    if (!ambientOn || !sfxOn) return;
    const a = audio(); if (!a || a.state !== "running") return;
    const gain = a.createGain();
    gain.gain.value = 0; gain.connect(master);
    gain.gain.linearRampToValueAtTime(1, a.currentTime + 2);
    const nodes = [];
    let timer;
    if (theme() === "light") {
      const len = a.sampleRate * 4, buf = a.createBuffer(1, len, a.sampleRate), d = buf.getChannelData(0);
      let last = 0;
      for (let i = 0; i < len; i++) { last = (last + 0.02 * (Math.random() * 2 - 1)) / 1.02; d[i] = last * 3.5; }   // desir angin
      const src = a.createBufferSource(); src.buffer = buf; src.loop = true;
      const f = a.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = 700;
      const g = a.createGain(); g.gain.value = 0.05;
      const lfo = a.createOscillator(), lg = a.createGain(); lfo.frequency.value = 0.12; lg.gain.value = 0.035;
      lfo.connect(lg); lg.connect(g.gain);
      src.connect(f); f.connect(g); g.connect(gain); src.start(); lfo.start();
      nodes.push(src, lfo);
      const chime = () => { if (amb) windChime(1 + Math.floor(Math.random() * 3), 0.25, 0.028); timer = setTimeout(chime, 2500 + Math.random() * 5000); };
      timer = setTimeout(chime, 1500);
    } else {
      [55, 82.4, 110.3].forEach((fq, i) => {
        const o = a.createOscillator(), g = a.createGain(), f = a.createBiquadFilter();
        o.type = i === 2 ? "triangle" : "sawtooth"; o.frequency.value = fq; o.detune.value = i * 4;
        f.type = "lowpass"; f.frequency.value = 220; g.gain.value = 0.018;
        o.connect(f); f.connect(g); g.connect(gain); o.start(); nodes.push(o);
      });
      const blip = () => {
        if (amb && sfxOn) { const f = [1760, 2093, 2637, 3136][Math.floor(Math.random() * 4)]; synth(f, 0, 0.04, 0.008, "sine"); synth(f * 1.5, 0.09, 0.04, 0.006, "sine"); }
        timer = setTimeout(blip, 4000 + Math.random() * 6000);
      };
      timer = setTimeout(blip, 3000);
    }
    amb = { gain, nodes, stop() { clearTimeout(timer); } };
  }
  function stopAmbient() {
    if (!amb || !ctx) { amb = null; return; }
    const { gain, nodes } = amb; amb.stop(); amb = null;
    gain.gain.cancelScheduledValues(ctx.currentTime);
    gain.gain.setValueAtTime(gain.gain.value, ctx.currentTime);
    gain.gain.linearRampToValueAtTime(0, ctx.currentTime + 0.6);
    setTimeout(() => nodes.forEach(n => { try { n.stop(); } catch (e) {} }), 700);
  }

  /* ---------- tombol pojok ---------- */
  function paintTools() {
    const t = document.getElementById("theme-toggle");
    const s = document.getElementById("sound-toggle");
    const m = document.getElementById("ambient-toggle");
    if (t) { t.textContent = theme() === "dark" ? "☀️" : "🌙"; t.title = theme() === "dark" ? "Ganti ke tema terang" : "Ganti ke tema gelap"; }
    if (s) { s.textContent = sfxOn ? "🔔" : "🔕"; s.classList.toggle("off", !sfxOn); s.title = sfxOn ? "Matikan efek suara" : "Nyalakan efek suara"; }
    if (m) { m.textContent = theme() === "dark" ? "🎧" : "🍃"; m.classList.toggle("off", !ambientOn); m.title = ambientOn ? "Matikan suara latar" : "Nyalakan suara latar"; }
  }
  function setTheme(next) {
    const apply = () => { root.setAttribute("data-theme", next); store.set("pq-theme", next); paintTools(); };
    if (document.startViewTransition) document.startViewTransition(apply); else apply();
    setTimeout(() => { play("theme"); startAmbient(); }, 50);
  }

  /* ---------- efek tekan ---------- */
  function ripple(el, e) {
    const r = el.getBoundingClientRect(), s = Math.max(r.width, r.height), x = document.createElement("span");
    x.className = "ripple"; x.style.width = x.style.height = s + "px";
    x.style.left = (e.clientX - r.left - s / 2) + "px"; x.style.top = (e.clientY - r.top - s / 2) + "px";
    el.appendChild(x); setTimeout(() => x.remove(), 600);
  }
  const PRESSABLE = ".btn, .nav-btn, .step, .chip-pick span, .tab, .go, .tool, .mini-stat, .race-card";
  document.addEventListener("pointerdown", (e) => {
    const el = e.target.closest(PRESSABLE);
    if (!el) return;
    if (getComputedStyle(el).position === "static") el.style.position = "relative";
    el.style.overflow = "hidden";
    ripple(el, e);
  });

  document.addEventListener("click", (e) => {
    const el = e.target.closest("a, button, .chip-pick");
    if (!el || el.disabled) return;
    if (!ambStarted) { ambStarted = true; setTimeout(startAmbient, 100); }
    play(el.dataset.sfx || "click");
    if (el.tagName === "A" && el.href && !el.target && el.origin === location.origin && !e.ctrlKey && !e.metaKey && !el.hasAttribute("download")) {
      e.preventDefault();
      document.body.classList.add("leaving");
      setTimeout(() => { location.href = el.href; }, 220);
    }
  });
  let ambStarted = false;
  document.addEventListener("keydown", () => { if (!ambStarted) { ambStarted = true; setTimeout(startAmbient, 100); } }, { once: true });

  document.addEventListener("submit", (e) => {
    const form = e.target;
    if (form.dataset.sending) { e.preventDefault(); return; }
    e.preventDefault();
    form.dataset.sending = "1";
    form.querySelectorAll("button").forEach(b => b.classList.add("busy"));
    if (!form.closest(".login-card")) document.body.classList.add("leaving");
    setTimeout(() => form.submit(), Number(form.dataset.delay) || 200);
  });

  /* ---------- LEVEL UP ---------- */
  function levelUp(text) {
    const m = (text || "").match(/LEVEL UP!\s*([^!]*!?)/i);
    const box = document.createElement("div");
    box.className = "levelup";
    box.innerHTML = '<div class="levelup-rays"></div><div class="levelup-text">LEVEL UP!</div><div class="levelup-sub"></div>';
    box.querySelector(".levelup-sub").textContent = m ? m[1] : "";
    document.body.appendChild(box);
    box.addEventListener("click", () => box.remove());
    setTimeout(() => box.classList.add("out"), 2400);
    setTimeout(() => box.remove(), 3000);
    play("levelup");
  }

  /* ---------- notifikasi ---------- */
  window.showToast = function (text) {
    const toast = document.getElementById("toast"), body = document.getElementById("toast-body");
    if (!toast) return;
    body.textContent = text;
    toast.classList.remove("hidden");
    clearTimeout(window._toastTimer);
    window._toastTimer = setTimeout(() => toast.classList.add("hidden"), 5000);
  };

  window.addEventListener("DOMContentLoaded", () => {
    paintTools();
    document.getElementById("theme-toggle")?.addEventListener("click", (e) => { e.stopPropagation(); setTheme(theme() === "dark" ? "light" : "dark"); });
    document.getElementById("sound-toggle")?.addEventListener("click", (e) => {
      e.stopPropagation(); sfxOn = !sfxOn; store.set("pq-sound", sfxOn ? "on" : "off"); paintTools();
      if (sfxOn) { play("success"); startAmbient(); } else stopAmbient();
    });
    document.getElementById("ambient-toggle")?.addEventListener("click", (e) => {
      e.stopPropagation(); ambientOn = !ambientOn; store.set("pq-ambient", ambientOn ? "on" : "off"); paintTools();
      ambientOn ? startAmbient() : stopAmbient();
    });

    const toast = document.getElementById("toast");
    if (toast) {
      toast.addEventListener("click", () => toast.classList.add("hidden"));
      const msg = document.getElementById("toast-body").textContent.trim();
      if (msg) {
        window._toastTimer = setTimeout(() => toast.classList.add("hidden"), 5000);
        if (/LEVEL UP/i.test(msg)) levelUp(msg);
        else if (/naik ke Lv/i.test(msg)) play("reward");
        else if (/salah|gagal|sudah dipakai|tidak sama|dulu/i.test(msg)) play("error");
        else if (/coin|EXP|Quest baru/i.test(msg)) play("success");
      }
    }

    const welcome = document.getElementById("welcome");
    if (welcome) {
      [0.9, 1.4, 2.0].forEach(t => setTimeout(() => play("soft"), t * 1000));
      setTimeout(() => play("levelup"), 2400);
      welcome.addEventListener("click", () => { welcome.classList.add("done"); setTimeout(() => welcome.remove(), 500); });
      setTimeout(() => welcome.remove(), 5300);
    }
  });

  window.SFX = { play, levelUp, startAmbient, theme };
})();
