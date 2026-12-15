# Профильді өңдеу: «Сөйлеймін» түрінде деңгей өрісі жасырылады
from browser import document

level = document.select_one("[data-level-field]")
kind = document[level.attrs["data-kind-id"]]


def sync(*_):
    level.hidden = kind.value == "speaks"


kind.bind("change", sync)
sync()
