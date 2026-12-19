// AI сөздік (Google Translate + AI түсіндірмесі)
(function () {
  const body = document.body;
  const lookupUrl = body.dataset.aiUrl;
  const wordAddUrl = body.dataset.wordAddUrl;
  if (!lookupUrl) return;

  const esc = (s) =>
    String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const SPEECH_LANGS = {
    en: "en-US", de: "de-DE", fr: "fr-FR", es: "es-ES", it: "it-IT", pt: "pt-PT", ru: "ru-RU",
    kk: "kk-KZ", zh: "zh-CN", ko: "ko-KR", ja: "ja-JP", tr: "tr-TR", ar: "ar-SA", uz: "uz-UZ",
  };

  function speak(text, lang) {
    if (!("speechSynthesis" in window)) return;
    const u = new SpeechSynthesisUtterance(text);
    if (SPEECH_LANGS[lang]) u.lang = SPEECH_LANGS[lang];
    u.rate = 0.9;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  }

  async function lookup(text, opts = {}) {
    const res = await fetch(lookupUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": window.getCookie("csrftoken") },
      body: JSON.stringify({ text, source: opts.source || "auto", target: opts.target || "", context: opts.context || "" }),
    });
    // сервер құлаған кезде жауап JSON емес, HTML болады
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) throw new Error(data.error || gettext("Аударма алу мүмкін болмады."));
    return data.data;
  }

  async function addToDictionary(d) {
    const form = new FormData();
    form.append("word", d.text);
    form.append("translation", d.translation || "");
    form.append("transcription", d.transcription || "");
    form.append("part_of_speech", (d.part_of_speech || "").slice(0, 60));
    form.append("meaning", d.meaning || "");
    const ex = (d.examples || [])[0];
    form.append("example", ex ? ex.text.slice(0, 300) : "");
    form.append("examples_json", JSON.stringify(d.examples || []));
    if (d.source && d.source !== "auto") form.append("language_code", d.source);
    const res = await fetch(wordAddUrl, {
      method: "POST",
      headers: { "X-CSRFToken": window.getCookie("csrftoken"), "X-Requested-With": "XMLHttpRequest" },
      body: form,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) throw new Error(data.error || gettext("Сақтау мүмкін болмады."));
    return data;
  }

  function loadingHtml(text) {
    return `<div class="ai-skeleton" aria-busy="true" aria-label="${esc(interpolate(gettext("«%s» сөзі жүктеліп жатыр"), [text]))}"><i class="sk sk-title"></i><i class="sk sk-line"></i><i class="sk sk-block"></i><i class="sk sk-line"></i><i class="sk sk-line short"></i></div>`;
  }

  function errorHtml(message) {
    return `<div class="alert alert-error">${esc(message)}</div>`;
  }

  function renderHtml(d, opts = {}) {
    const chips = (arr, cls = "") => (arr || []).map((a) => `<span class="chip ${cls}">${esc(a)}</span>`).join("");
    const examples = (d.examples || [])
      .map(
        (e) => `<li><button type="button" class="speak-btn" data-speak="${esc(e.text)}" title="${gettext("Тыңдау")}">${gettext("Тыңдау")}</button>
          <div><span>${esc(e.text)}</span>${e.translation ? `<small>${esc(e.translation)}</small>` : ""}</div></li>`
      )
      .join("");
    return `
      <div class="ai-card">
        <div class="ai-head">
          <div>
            <div class="ai-word">${esc(d.text)} <button type="button" class="speak-btn" data-speak="${esc(d.text)}" title="${gettext("Тыңдау")}">${gettext("Тыңдау")}</button></div>
            <div class="ai-meta">
              ${d.transcription ? `<span class="ai-transcription">${esc(d.transcription)}</span>` : ""}
              ${d.part_of_speech ? `<span class="chip chip-soft">${esc(d.part_of_speech)}</span>` : ""}
              ${d.source_label ? `<span class="muted small">${esc(d.source_label)} → ${esc(d.target_label || "")}</span>` : ""}
            </div>
          </div>
        </div>
        <div class="ai-translation">${esc(d.translation || "")}</div>
        ${d.alternatives && d.alternatives.length ? `<div class="ai-row"><span class="ai-label">${gettext("Басқа аудармалар")}</span>${chips(d.alternatives)}</div>` : ""}
        ${d.meaning ? `<div class="ai-row"><span class="ai-label">${gettext("Мағынасы")}</span><p>${esc(d.meaning)}</p></div>` : ""}
        ${examples ? `<div class="ai-row"><span class="ai-label">${gettext("Мысалдар")}</span><ul class="ai-examples">${examples}</ul></div>` : ""}
        ${d.synonyms && d.synonyms.length ? `<div class="ai-row"><span class="ai-label">${gettext("Синонимдер")}</span>${chips(d.synonyms, "chip-learning")}</div>` : ""}
        ${d.tip ? `<div class="ai-tip">${esc(d.tip)}</div>` : ""}
        ${!d.ai_enabled ? `<div class="ai-note">${gettext("AI кілті қосылмаған, сондықтан тек Google Translate нәтижесі көрсетілді.")}</div>` : ""}
        <div class="ai-foot">
          <span class="muted small">${esc((d.providers || []).join(" + "))}</span>
          <div class="btn-row">
            <a class="btn btn-ghost btn-sm" href="${esc(d.google_url)}" target="_blank" rel="noopener">${gettext("Google Translate-те ашу")}</a>
            ${opts.hideAdd ? "" : `<button type="button" class="btn btn-primary btn-sm" data-ai-add>${gettext("Сөздікке қосу")}</button>`}
          </div>
        </div>
      </div>`;
  }

  function bindCard(container, d) {
    container.querySelectorAll("[data-speak]").forEach((btn) =>
      btn.addEventListener("click", () => speak(btn.dataset.speak, d.source))
    );
    const add = container.querySelector("[data-ai-add]");
    if (add) {
      add.addEventListener("click", async () => {
        add.disabled = true;
        add.textContent = gettext("Сақталуда…");
        try {
          await addToDictionary(d);
          add.textContent = gettext("Сөздікке қосылды");
          add.classList.replace("btn-primary", "btn-light");
        } catch (e) {
          add.disabled = false;
          add.textContent = gettext("Сөздікке қосу");
          alert(e.message);
        }
      });
    }
  }

  async function showIn(container, text, opts = {}) {
    container.innerHTML = loadingHtml(text);
    try {
      const d = await lookup(text, opts);
      container.innerHTML = renderHtml(d, opts);
      bindCard(container, d);
      return d;
    } catch (e) {
      container.innerHTML = errorHtml(e.message);
      return null;
    }
  }

  // Глобалдық диалог
  const dialog = document.getElementById("ai-dialog");
  const dialogForm = document.getElementById("ai-dialog-form");
  const dialogInput = document.getElementById("ai-dialog-input");
  const dialogResult = document.getElementById("ai-dialog-result");
  let dialogContext = "";

  function openDialog(text = "", opts = {}) {
    if (!dialog) return;
    dialogContext = opts.context || "";
    if (typeof dialog.showModal === "function") {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute("open", "");
    }
    dialogInput.value = text;
    if (text) showIn(dialogResult, text, { context: dialogContext, source: opts.source });
    else dialogInput.focus();
  }

  if (dialog) {
    dialogInput.addEventListener("input", () => { dialogContext = ""; });
    dialogForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const text = dialogInput.value.trim();
      if (text) showIn(dialogResult, text, { context: dialogContext });
    });
    dialog.querySelector("[data-ai-close]").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (e) => { if (e.target === dialog) dialog.close(); });
    document.querySelectorAll("[data-ai-open]").forEach((btn) => btn.addEventListener("click", () => openDialog()));
  }

  // Кез келген беттегі шағын іздеу формасы: <form data-ai-inline><input>…</form>
  document.querySelectorAll("[data-ai-inline]").forEach((form) => {
    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const input = form.querySelector("input");
      const text = input.value.trim();
      if (text) { openDialog(text); input.value = ""; }
    });
  });

  window.LinguaAI = { lookup, addToDictionary, renderHtml, bindCard, showIn, openDialog, speak, esc };
})();
