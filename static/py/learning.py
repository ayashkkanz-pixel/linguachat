# Сөз формасын AI арқылы толтыру және сөздік кестесіндегі «Тыңдау» батырмалары
from browser import aio, document, window

import ai
from i18n import gettext as _, interpolate
from main import esc, json_script, parse_json

codes = json_script("language-codes") or {}


def _init_word_form(form):
    btn = form.select_one("[data-ai-fill]")
    status = form.select_one("[data-ai-status]")
    preview = form.select_one("[data-ai-examples]")

    def f(name):
        return form.select_one(f'[name="{name}"]')

    def render_examples(examples):
        if not examples:
            preview.html = ""
            return
        items = "".join(ai.example_item(e, with_speak=False) for e in examples)
        preview.html = f'<span class="ai-label">{_("AI мысалдары (сөзбен бірге сақталады)")}</span><ul class="ai-examples">{items}</ul>'

    # Өңдеу бетінде бұрыннан бар мысалдарды көрсету
    render_examples(parse_json(f("examples_json").value or "[]"))

    async def fill():
        word = f("word").value.strip()
        if not word:
            f("word").focus()
            return
        lang_id = f("language").value
        btn.disabled = True
        status.html = f'<span class="spinner"></span> {esc(interpolate(_("AI «%s» сөзін талдап жатыр…"), [word]))}'
        try:
            d = await ai.lookup(word, source=codes.get(lang_id) or "auto")
            examples = d.get("examples") or []
            f("translation").value = d.get("translation") or ""
            f("transcription").value = d.get("transcription") or ""
            f("meaning").value = d.get("meaning") or ""
            f("part_of_speech").value = (d.get("part_of_speech") or "")[:60]
            f("example").value = examples[0]["text"][:300] if examples else ""
            f("examples_json").value = window.JSON.stringify(examples)
            render_examples(examples)
            # Тіл таңдалмаса — AI анықтаған тілді қоямыз
            if not lang_id and d.get("source"):
                match = next((k for k, code in codes.items()
                             if code == d["source"]), None)
                if match:
                    f("language").value = match
            alternatives = d.get("alternatives") or []
            alt = " " + interpolate(_("Басқа нұсқалар: %s."),
                                    [", ".join(alternatives[:3])]) if alternatives else ""
            done = interpolate(_("Толтырылды (%s)."), [
                               " + ".join(d.get("providers") or [])])
            status.html = f'<span class="ok">{esc(done)}{esc(alt)}</span>'
        except Exception as e:
            status.html = f'<span class="error">{esc(str(e))}</span>'
        finally:
            btn.disabled = False

    def on_word_key(ev):
        if ev.key == "Enter" and not f("translation").value:
            ev.preventDefault()
            aio.run(fill())

    btn.bind("click", lambda ev: aio.run(fill()))
    f("word").bind("keydown", on_word_key)


for word_form in document.select("[data-word-form]"):
    _init_word_form(word_form)

for speak_btn in document.select("[data-speak-word]"):
    speak_btn.bind(
        "click", lambda ev, b=speak_btn: ai.speak(
            b.attrs["data-speak-word"], b.attrs.get("data-lang"))
    )
