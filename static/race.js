/* race.js - membuka satu dari tiga kartu ras. Hasil undiannya sudah ditentukan RaceGacha di server. */
(function () {
  const cards = [...document.querySelectorAll(".card")];
  cards.forEach((card) => card.addEventListener("click", () => {
    cards.forEach((c) => { c.disabled = true; c.classList.add(c === card ? "chosen" : "gone"); });
    card.querySelector(".card-back").hidden = true;
    card.querySelector(".card-front").hidden = false;
    document.getElementById("odds").hidden = true;
    document.getElementById("ask").textContent = "Takdirmu sudah terbuka.";
    const result = document.getElementById("result");
    result.hidden = false;
    result.scrollIntoView({ behavior: "smooth", block: "nearest" });
    SFX.play("open");
  }));
})();
