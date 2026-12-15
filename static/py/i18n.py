# Клиенттік мәтіндердің аудармасы (Django JSONCatalog арқылы)
from browser import document, window


def _load_catalog():
    # Беттің басқа скрипттері аудармаға тәуелді, сондықтан каталог синхронды жүктеледі
    req = window.XMLHttpRequest.new()
    req.open("GET", document.body.attrs.get("data-i18n-url"), False)
    req.send()
    if req.status != 200:
        return {}
    return window.JSON.parse(req.responseText).catalog.to_dict()


_catalog = _load_catalog()


def gettext(msgid):
    value = _catalog.get(msgid, msgid)
    # көпше түрдегі жолдар тізім болып келеді
    return value if isinstance(value, str) else value[0]


def interpolate(fmt, args):
    for arg in args:
        fmt = fmt.replace("%s", str(arg), 1)
    return fmt
