# AI сөздік (Google Translate + AI түсіндірмесі)
from browser import aio, document, window

from i18n import gettext as _, interpolate
from main import csrf_headers, esc, fetch_json

lookup_url = document.body.attrs.get("data-ai-url")
word_add_url = document.body.attrs.get("data-word-add-url")

SPEECH_LANGS = {
    "en": "en-US", "de": "de-DE", "fr": "fr-FR", "es": "es-ES", "it": "it-IT", "pt": "pt-PT", "ru": "ru-RU",
    "kk": "kk-KZ", "zh": "zh-CN", "ko": "ko-KR", "ja": "ja-JP", "tr": "tr-TR", "ar": "ar-SA", "uz": "uz-UZ",
}


def speak(text, lang=None):
    if not hasattr(window, "speechSynthesis"):
        return
    utterance = window.SpeechSynthesisUtterance.new(text)
    if lang in SPEECH_LANGS:
        utterance.lang = SPEECH_LANGS[lang]
    utterance.rate = 0.9
    window.speechSynthesis.cancel()
    window.speechSynthesis.speak(utterance)


async def lookup(text, source="auto", target="", context=""):
    payload = {"text": text, "source": source or "auto",
               "target": target or "", "context": context or ""}
    res, data = await fetch_json(
        lookup_url, "POST", window.JSON.stringify(payload), csrf_headers(
            **{"Content-Type": "application/json"})
    )
    if not res.ok or not data.get("ok"):
        raise RuntimeError(data.get("error") or _(
            "Аударма алу мүмкін болмады."))
    return data["data"]


async def add_to_dictionary(d):
    form = window.FormData.new()
    examples = d.get("examples") or []
    form.append("word", d["text"])
    form.append("translation", d.get("translation") or "")
    form.append("transcription", d.get("transcription") or "")
    form.append("part_of_speech", (d.get("part_of_speech") or "")[:60])
    form.append("meaning", d.get("meaning") or "")
    form.append("example", examples[0]["text"][:300] if examples else "")
    form.append("examples_json", window.JSON.stringify(examples))
    if d.get("source") and d["source"] != "auto":
        form.append("language_code", d["source"])
    res, data = await fetch_json(word_add_url, "POST", form, csrf_headers(**{"X-Requested-With": "XMLHttpRequest"}))
    if not res.ok or not data.get("ok"):
        raise RuntimeError(data.get("error") or _("Сақтау мүмкін болмады."))
    return data


def loading_html(text):
    label = esc(interpolate(_("«%s» сөзі жүктеліп жатыр"), [text]))
    return (
        f'<div class="ai-skeleton" aria-busy="true" aria-label="{label}"><i class="sk sk-title"></i>'
        '<i class="sk sk-line"></i><i class="sk sk-block"></i><i class="sk sk-line"></i><i class="sk sk-line short"></i></div>'
    )


def error_html(message):
    return f'<div class="alert alert-error">{esc(message)}</div>'


def _chips(items, cls=""):
    return "".join(f'<span class="chip {cls}">{esc(a)}</span>' for a in items or [])


def _row(label, content):
    return f'<div class="ai-row"><span class="ai-label">{label}</span>{content}</div>'


def example_item(e, with_speak=True):
    speak_btn = ""
    if with_speak:
        listen = _("Тыңдау")
        speak_btn = f'<button type="button" class="speak-btn" data-speak="{esc(e["text"])}" title="{listen}">{listen}</button>'
    translation = f'<small>{esc(e["translation"])}</small>' if e.get(
        "translation") else ""
    return f'<li>{speak_btn}<div><span>{esc(e["text"])}</span>{translation}</div></li>'


def render_html(d, hide_add=False):
    listen = _("Тыңдау")
    examples = "".join(example_item(e) for e in d.get("examples") or [])
    meta = ""
    if d.get("transcription"):
        meta += f'<span class="ai-transcription">{esc(d["transcription"])}</span>'
    if d.get("part_of_speech"):
        meta += f'<span class="chip chip-soft">{esc(d["part_of_speech"])}</span>'
    if d.get("source_label"):
        meta += f'<span class="muted small">{esc(d["source_label"])} → {esc(d.get("target_label") or "")}</span>'

    rows = ""
    if d.get("alternatives"):
        rows += _row(_("Басқа аудармалар"), _chips(d["alternatives"]))
    if d.get("meaning"):
        rows += _row(_("Мағынасы"), f"<p>{esc(d['meaning'])}</p>")
    if examples:
        rows += _row(_("Мысалдар"), f'<ul class="ai-examples">{examples}</ul>')
    if d.get("synonyms"):
        rows += _row(_("Синонимдер"), _chips(d["synonyms"], "chip-learning"))
    if d.get("tip"):
        rows += f'<div class="ai-tip">{esc(d["tip"])}</div>'
    if not d.get("ai_enabled"):
        rows += f'<div class="ai-note">{_("AI кілті қосылмаған, сондықтан тек Google Translate нәтижесі көрсетілді.")}</div>'

    add_btn = "" if hide_add else f'<button type="button" class="btn btn-primary btn-sm" data-ai-add>{_("Сөздікке қосу")}</button>'
    return f"""
      <div class="ai-card">
        <div class="ai-head">
          <div>
            <div class="ai-word">{esc(d["text"])} <button type="button" class="speak-btn" data-speak="{esc(d["text"])}" title="{listen}">{listen}</button></div>
            <div class="ai-meta">{meta}</div>
          </div>
        </div>
        <div class="ai-translation">{esc(d.get("translation") or "")}</div>
        {rows}
        <div class="ai-foot">
          <span class="muted small">{esc(" + ".join(d.get("providers") or []))}</span>
          <div class="btn-row">
            <a class="btn btn-ghost btn-sm" href="{esc(d.get("google_url"))}" target="_blank" rel="noopener">{_("Google Translate-те ашу")}</a>
            {add_btn}
          </div>
        </div>
      </div>"""


def bind_card(container, d):
    for btn in container.select("[data-speak]"):
        btn.bind("click", lambda ev, btn=btn: speak(
            btn.attrs["data-speak"], d.get("source")))

    add = container.select_one("[data-ai-add]")
    if not add:
        return

    async def save():
        add.disabled = True
        add.text = _("Сақталуда…")
        try:
            await add_to_dictionary(d)
            add.text = _("Сөздікке қосылды")
            add.classList.replace("btn-primary", "btn-light")
        except Exception as e:
            add.disabled = False
            add.text = _("Сөздікке қосу")
            window.alert(str(e))

    add.bind("click", lambda ev: aio.run(save()))


async def show_in(container, text, source="auto", target="", context="", hide_add=False):
    container.html = loading_html(text)
    try:
        d = await lookup(text, source, target, context)
    except Exception as e:
        container.html = error_html(str(e))
        return None
    container.html = render_html(d, hide_add)
    bind_card(container, d)
    return d


# Глобалдық диалог
dialog = document.select_one("#ai-dialog")
_dialog_context = ""


def open_dialog(text="", context="", source=None):
    global _dialog_context
    if not dialog:
        return
    _dialog_context = context
    if hasattr(dialog, "showModal"):
        if not dialog.open:
            dialog.showModal()
    else:
        dialog.setAttribute("open", "")
    dialog_input = document["ai-dialog-input"]
    dialog_input.value = text
    if text:
        aio.run(show_in(document["ai-dialog-result"],
                text, source=source, context=_dialog_context))
    else:
        dialog_input.focus()


def _init_dialog():
    dialog_input = document["ai-dialog-input"]

    def reset_context(ev):
        global _dialog_context
        _dialog_context = ""

    def search(ev):
        ev.preventDefault()
        text = dialog_input.value.strip()
        if text:
            aio.run(show_in(document["ai-dialog-result"],
                    text, context=_dialog_context))

    def close_on_backdrop(ev):
        if ev.target == dialog:
            dialog.close()

    dialog_input.bind("input", reset_context)
    document["ai-dialog-form"].bind("submit", search)
    dialog.select_one("[data-ai-close]").bind("click",
                                              lambda ev: dialog.close())
    dialog.bind("click", close_on_backdrop)
    for btn in document.select("[data-ai-open]"):
        btn.bind("click", lambda ev: open_dialog())


def _init_inline_forms():
    # Кез келген беттегі шағын іздеу формасы: <form data-ai-inline><input>…</form>
    for form in document.select("[data-ai-inline]"):
        def submit(ev, form=form):
            ev.preventDefault()
            field = form.select_one("input")
            text = field.value.strip()
            if text:
                open_dialog(text)
                field.value = ""

        form.bind("submit", submit)


if lookup_url:
    if dialog:
        _init_dialog()
    _init_inline_forms()
