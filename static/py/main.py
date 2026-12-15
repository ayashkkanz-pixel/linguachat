# Жалпы мінез-құлық: мобильді мәзір, тіл мәзірі, хабарландырулар және ортақ көмекші функциялар
from browser import document, window
import javascript

_ESCAPES = {"&": "&amp;", "<": "&lt;",
            ">": "&gt;", '"': "&quot;", "'": "&#39;"}


def esc(value):
    return "".join(_ESCAPES.get(c, c) for c in str("" if value is None else value))


def get_cookie(name):
    for row in document.cookie.split("; "):
        if row.startswith(name + "="):
            return window.decodeURIComponent(row.split("=", 1)[1])
    return ""


def closest(node, selector):
    try:
        return node.closest(selector)
    except KeyError:  # Brython сәйкес ата-ана болмаса KeyError лақтырады
        return None


def first(items):
    return items[0] if len(items) else None


def to_py(value):
    """JSON.parse нәтижесін Python dict/list-ке айналдырады (null → None)."""
    if value is javascript.NULL or value is javascript.UNDEFINED:
        return None
    if type(value).__name__ == "JavascriptArray" or isinstance(value, list):
        return [to_py(v) for v in value]
    if type(value).__name__ == "JSObject":
        value = value.to_dict()
    if isinstance(value, dict):
        return {k: to_py(v) for k, v in value.items()}
    return value


def parse_json(text):
    return to_py(window.JSON.parse(text))


def json_script(element_id):
    el = document.select_one("#" + element_id)
    return parse_json(el.text) if el else None


async def fetch_json(url, method="GET", body=None, headers=None):
    """(response, data) қайтарады; жауап JSON болмаса data = {} (мысалы, сервер құлағанда HTML келеді)."""
    options = {"method": method, "headers": headers or {}}
    if body is not None:
        options["body"] = body
    res = await window.fetch(url, options)
    try:
        data = to_py(await res.json())
    except Exception:
        data = {}
    return res, data if isinstance(data, dict) else {}


def csrf_headers(**extra):
    return {"X-CSRFToken": get_cookie("csrftoken"), **extra}


def _init_nav():
    toggle = document.select_one("[data-nav-toggle]")
    nav = document.select_one("[data-nav]")
    if toggle and nav:
        toggle.bind("click", lambda ev: nav.classList.toggle("open"))

    lang_menu = document.select_one("[data-lang-menu]")
    if lang_menu:
        def close_on_outside_click(ev):
            if not lang_menu.contains(ev.target):
                lang_menu.open = False

        def close_on_escape(ev):
            if ev.key == "Escape":
                lang_menu.open = False

        document.bind("click", close_on_outside_click)
        document.bind("keydown", close_on_escape)


def _init_toasts():
    for toast in document.select("[data-toast]"):
        def close(*_, toast=toast):
            toast.remove()

        btn = toast.select_one("[data-close]")
        if btn:
            btn.bind("click", close)
        window.setTimeout(close, 4500)


def _init_forms():
    # <form data-confirm="..."> — жіберер алдында растау сұрайды
    for form in document.select("form[data-confirm]"):
        def confirm(ev, form=form):
            if not window.confirm(form.attrs["data-confirm"]):
                ev.preventDefault()

        form.bind("submit", confirm)

    # <input data-autosubmit> — файл таңдалған соң форманы бірден жібереді
    for field in document.select("[data-autosubmit]"):
        field.bind("change", lambda ev: ev.target.form.submit())


_init_nav()
_init_toasts()
_init_forms()
