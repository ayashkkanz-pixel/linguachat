// Сөз формасын AI арқылы толтыру
(function () {
  const codesEl = document.getElementById("language-codes");
  const codes = codesEl ? JSON.parse(codesEl.textContent) : {};

  document.querySelectorAll("[data-word-form]").forEach((form) => {
    const btn = form.querySelector("[data-ai-fill]");
    const status = form.querySelector("[data-ai-status]");
    const preview = form.querySelector("[data-ai-examples]");
    const f = (name) => form.querySelector(`[name="${name}"]`);

    function renderExamples(list) {
      if (!list || !list.length) { preview.innerHTML = ""; return; }
      const esc = window.LinguaAI.esc;
      preview.innerHTML = `<span class="ai-label">${gettext("AI мысалдары (сөзбен бірге сақталады)")}</span><ul class="ai-examples">${list
        .map((e) => `<li><div><span>${esc(e.text)}</span>${e.translation ? `<small>${esc(e.translation)}</small>` : ""}</div></li>`)
        .join("")}</ul>`;
    }

    // Өңдеу бетінде бұрыннан бар мысалдарды көрсету
    renderExamples(JSON.parse(f("examples_json").value || "[]"));

    async function fill() {
      const word = f("word").value.trim();
      if (!word) { f("word").focus(); return; }
      if (!window.LinguaAI) return;
      const langId = f("language").value;
      btn.disabled = true;
      status.innerHTML = `<span class="spinner"></span> ${window.LinguaAI.esc(interpolate(gettext("AI «%s» сөзін талдап жатыр…"), [word]))}`;
      try {
        const d = await window.LinguaAI.lookup(word, { source: codes[langId] || "auto" });
        f("translation").value = d.translation || "";
        f("transcription").value = d.transcription || "";
        f("meaning").value = d.meaning || "";
        f("part_of_speech").value = (d.part_of_speech || "").slice(0, 60);
        const ex = (d.examples || [])[0];
        f("example").value = ex ? ex.text.slice(0, 300) : "";
        f("examples_json").value = JSON.stringify(d.examples || []);
        renderExamples(d.examples);
        // Тіл таңдалмаса — AI анықтаған тілді қоямыз
        if (!langId && d.source) {
          const id = Object.keys(codes).find((k) => codes[k] === d.source);
          if (id) f("language").value = id;
        }
        const alt = d.alternatives && d.alternatives.length ? " " + interpolate(gettext("Басқа нұсқалар: %s."), [d.alternatives.slice(0, 3).join(", ")]) : "";
        status.innerHTML = `<span class="ok">${window.LinguaAI.esc(interpolate(gettext("Толтырылды (%s)."), [(d.providers || []).join(" + ")]))}${window.LinguaAI.esc(alt)}</span>`;
      } catch (e) {
        status.innerHTML = `<span class="error">${window.LinguaAI.esc(e.message)}</span>`;
      } finally {
        btn.disabled = false;
      }
    }

    btn.addEventListener("click", fill);
    f("word").addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !f("translation").value) { e.preventDefault(); fill(); }
    });
  });

  // Сөздік кестесіндегі «Тыңдау» батырмалары
  document.querySelectorAll("[data-speak-word]").forEach((btn) =>
    btn.addEventListener("click", () => window.LinguaAI && window.LinguaAI.speak(btn.dataset.speakWord, btn.dataset.lang))
  );
})();
