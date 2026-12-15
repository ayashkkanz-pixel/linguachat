# AI аудармашы беті: аудару, тілдерді ауыстыру, жылдам мысалдар және соңғы іздеулер
from browser import aio, document

import ai
from i18n import gettext as _
from main import closest, esc

text = document["tr-text"]
source = document["tr-source"]
target = document["tr-target"]
result = document["translator-result"]
history = document["translator-history"]
seen = []


def add_history(word):
    if not word or word in seen:
        return
    seen.insert(0, word)
    chips = "".join(
        f'<button type="button" class="chip" data-quick="{esc(w)}">{esc(w)}</button>' for w in seen[:10])
    history.html = f'<span class="muted small">{_("Соңғы іздеулер:")}</span> {chips}'


async def run():
    value = text.value.strip()
    if not value:
        return
    if await ai.show_in(result, value, source=source.value, target=target.value):
        add_history(value)


def on_submit(ev):
    ev.preventDefault()
    aio.run(run())


def on_key(ev):
    if ev.key == "Enter" and not ev.shiftKey:
        ev.preventDefault()
        aio.run(run())


def swap(ev):
    if source.value == "auto":
        return
    source.value, target.value = target.value, source.value


def on_quick(ev):
    quick = closest(ev.target, "[data-quick]")
    if quick:
        text.value = quick.attrs["data-quick"]
        aio.run(run())


document["translator-form"].bind("submit", on_submit)
text.bind("keydown", on_key)
document["tr-swap"].bind("click", swap)
document.bind("click", on_quick)
