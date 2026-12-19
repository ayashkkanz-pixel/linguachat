// Сөздерді қайталау: флэш-карточка және тест
(function () {
  const root = document.getElementById("practice");
  if (!root) return;

  const cards = JSON.parse(document.getElementById("cards-data").textContent);
  const translations = JSON.parse(document.getElementById("translations-data").textContent);
  const reviewUrl = (id) => root.dataset.reviewUrl.replace("/0/", `/${id}/`);

  const $ = (id) => document.getElementById(id);
  const cardsMode = $("cards-mode");
  const quizMode = $("quiz-mode");
  const finish = $("finish");
  const flashcard = $("flashcard");

  let mode = "cards";
  let index = 0;
  let known = 0;

  function review(id, result) {
    const body = new URLSearchParams({ result });
    fetch(reviewUrl(id), {
      method: "POST",
      headers: { "X-CSRFToken": window.getCookie("csrftoken") },
      body,
    }).catch(() => {});
  }

  function updateProgress() {
    $("progress-text").textContent = `${Math.min(index + 1, cards.length)} / ${cards.length}`;
    $("progress-bar").style.width = `${(index / cards.length) * 100}%`;
  }

  function showFinish() {
    cardsMode.hidden = true;
    quizMode.hidden = true;
    finish.hidden = false;
    $("progress-bar").style.width = "100%";
    $("finish-text").textContent = interpolate(gettext("Нәтиже: %s / %s сөз."), [known, cards.length]);
  }

  // Флэш-карточка
  function showCard() {
    if (index >= cards.length) return showFinish();
    const c = cards[index];
    flashcard.classList.remove("flipped");
    $("card-lang").textContent = c.language;
    $("card-word").textContent = c.word;
    setTimeout(() => {
      $("card-translation").textContent = c.translation;
      $("card-example").textContent = c.example || "";
    }, 150);
    updateProgress();
  }

  flashcard.addEventListener("click", () => flashcard.classList.toggle("flipped"));
  flashcard.addEventListener("keydown", (e) => {
    if (e.key === " " || e.key === "Enter") { e.preventDefault(); flashcard.classList.toggle("flipped"); }
  });
  $("btn-known").addEventListener("click", () => { review(cards[index].id, "known"); known++; index++; showCard(); });
  $("btn-unknown").addEventListener("click", () => { review(cards[index].id, "unknown"); index++; showCard(); });

  // Тест
  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }

  function showQuiz() {
    if (index >= cards.length) return showFinish();
    const c = cards[index];
    $("quiz-lang").textContent = c.language;
    $("quiz-word").textContent = c.word;
    $("quiz-feedback").textContent = "";
    $("quiz-next").hidden = true;
    const wrong = shuffle(translations.filter((t) => t !== c.translation)).slice(0, 3);
    const options = shuffle([c.translation, ...wrong]);
    const box = $("quiz-options");
    box.innerHTML = "";
    options.forEach((opt) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = opt;
      btn.addEventListener("click", () => {
        const ok = opt === c.translation;
        box.querySelectorAll("button").forEach((b) => {
          b.disabled = true;
          if (b.textContent === c.translation) b.classList.add("correct");
        });
        if (!ok) btn.classList.add("wrong");
        $("quiz-feedback").textContent = ok ? gettext("Дұрыс!") : interpolate(gettext("Қате. Дұрыс жауап: %s"), [c.translation]);
        if (ok) known++;
        review(c.id, ok ? "known" : "unknown");
        $("quiz-next").hidden = false;
      });
      box.appendChild(btn);
    });
    updateProgress();
  }
  $("quiz-next").addEventListener("click", () => { index++; showQuiz(); });

  // Режим ауыстыру
  document.querySelectorAll("[data-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (btn.dataset.mode === "quiz" && translations.length < 4) {
        alert(gettext("Тест үшін сөздікте кемінде 4 түрлі аударма болуы керек."));
        return;
      }
      document.querySelectorAll("[data-mode]").forEach((b) => b.classList.toggle("active", b === btn));
      mode = btn.dataset.mode;
      index = 0;
      known = 0;
      finish.hidden = true;
      cardsMode.hidden = mode !== "cards";
      quizMode.hidden = mode !== "quiz";
      mode === "cards" ? showCard() : showQuiz();
    });
  });

  showCard();
})();
