/* =====================================================================
   fokus.js - timer pomodoro. Hadiahnya dihitung server lewat FocusSession.
   ===================================================================== */
(function () {
  const $ = (id) => document.getElementById(id);
  const cfg = $("timer").dataset, demo = cfg.demo === "1";
  const length = { focus: demo ? 10 : cfg.focus * 60, rest: demo ? 5 : cfg.rest * 60 };
  const lines = document.querySelectorAll(".track-glow, .track-line");
  let mode = "focus", left = 0, endsAt = 0, timer = null;

  function draw() {
    const time = String(Math.floor(left / 60)).padStart(2, "0") + ":" + String(left % 60).padStart(2, "0");
    const label = mode === "focus" ? "Fokus" : "Istirahat";
    $("time").textContent = time;
    $("mode").textContent = label;
    $("tip").textContent = mode === "focus" ? "Fokus dulu, HP-nya disimpan ya." : "Minum air dan regangkan badan.";
    $("start").textContent = timer ? "Jeda" : "Mulai";
    lines.forEach((l) => l.setAttribute("stroke-dasharray", Math.max(0.01, left / length[mode] * 100) + " 100"));
    document.title = (timer ? time + " · " : "") + label + " · Productivity Quest";
  }
  function stop() { clearInterval(timer); timer = null; draw(); }
  function setMode(next) { stop(); mode = next; left = length[next]; draw(); }
  function start() {
    endsAt = Date.now() + left * 1000;                // dihitung dari jam, jadi tetap tepat walau tab ditinggal
    timer = setInterval(tick, 250);
    draw();
  }
  function tick() {
    left = Math.max(0, Math.ceil((endsAt - Date.now()) / 1000));
    if (left > 0) { draw(); return; }
    if (mode === "focus") { setMode("rest"); finishFocus(); }
    else { setMode("focus"); SFX.play("done"); App.showToast("ISTIRAHAT SELESAI", "Siap fokus lagi?"); }
  }
  async function finishFocus() {
    try {
      const answer = await fetch(cfg.api, { method: "POST" });
      if (!answer.ok || answer.redirected) throw new Error("gagal");
      const d = await answer.json();
      $("count").textContent = d.pomodoros;
      $("done-text").textContent = `Fokus ${d.minutes} menit tuntas`;
      $("done-gain").textContent = `+${d.xp} EXP ${d.stat}, +${d.gold} coin`;
      $("done-level").textContent = d.level > d.level_before ? `${d.stat} naik level ${d.level_before} › ${d.level}!` : "";
      App.openWindow("sesi-selesai");
    } catch (e) { SFX.play("error"); App.showToast("PERINGATAN", "Hadiah belum tersimpan. Pastikan web.py masih berjalan."); }
  }

  $("start").addEventListener("click", () => (timer ? stop() : start()));
  $("reset").addEventListener("click", () => setMode(mode));
  $("skip").addEventListener("click", () => setMode(mode === "focus" ? "rest" : "focus"));
  $("sesi-selesai").addEventListener("closed", () => { if (mode === "rest" && !timer) start(); });
  setMode("focus");
})();
