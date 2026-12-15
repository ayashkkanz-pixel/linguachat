# Сөздерді қайталау: флэш-карточка және тест
from browser import document, html, window

from i18n import gettext as _, interpolate
from main import csrf_headers, json_script

root = document["practice"]
cards = json_script("cards-data")
translations = json_script("translations-data")

cards_mode = document["cards-mode"]
quiz_mode = document["quiz-mode"]
finish = document["finish"]
flashcard = document["flashcard"]
state = {"mode": "cards", "index": 0, "known": 0}


def review(card_id, result):
    url = root.attrs["data-review-url"].replace("/0/", f"/{card_id}/")
    body = window.URLSearchParams.new({"result": result})
    window.fetch(url, {"method": "POST", "headers": csrf_headers(
    ), "body": body}).catch(lambda e: None)


def update_progress():
    index = state["index"]
    document["progress-text"].text = f"{min(index + 1, len(cards))} / {len(cards)}"
    document["progress-bar"].style.width = f"{index / len(cards) * 100}%"


def show_finish():
    cards_mode.hidden = True
    quiz_mode.hidden = True
    finish.hidden = False
    document["progress-bar"].style.width = "100%"
    document["finish-text"].text = interpolate(
        _("Нәтиже: %s / %s сөз."), [state["known"], len(cards)])


# Флэш-карточка
def show_card():
    if state["index"] >= len(cards):
        return show_finish()
    card = cards[state["index"]]
    flashcard.classList.remove("flipped")
    document["card-lang"].text = card["language"]
    document["card-word"].text = card["word"]

    def fill_back():  # аударма карточка бұрылып болғанша көрінбеуі үшін
        document["card-translation"].text = card["translation"]
        document["card-example"].text = card.get("example") or ""

    window.setTimeout(fill_back, 150)
    update_progress()


def flip_on_key(ev):
    if ev.key in (" ", "Enter"):
        ev.preventDefault()
        flashcard.classList.toggle("flipped")


def answer_card(known):
    review(cards[state["index"]]["id"], "known" if known else "unknown")
    state["known"] += int(known)
    state["index"] += 1
    show_card()


# Тест
def shuffle(items):
    items = list(items)
    for i in range(len(items) - 1, 0, -1):
        j = int(window.Math.random() * (i + 1))
        items[i], items[j] = items[j], items[i]
    return items


def show_quiz():
    if state["index"] >= len(cards):
        return show_finish()
    card = cards[state["index"]]
    correct = card["translation"]
    document["quiz-lang"].text = card["language"]
    document["quiz-word"].text = card["word"]
    document["quiz-feedback"].text = ""
    document["quiz-next"].hidden = True
    wrong = shuffle([t for t in translations if t != correct])[:3]
    box = document["quiz-options"]
    box.html = ""
    buttons = []

    def choose(chosen_btn, option):
        ok = option == correct
        for b, opt in buttons:
            b.disabled = True
            if opt == correct:
                b.classList.add("correct")
        if not ok:
            chosen_btn.classList.add("wrong")
        document["quiz-feedback"].text = _("Дұрыс!") if ok else interpolate(
            _("Қате. Дұрыс жауап: %s"), [correct])
        state["known"] += int(ok)
        review(card["id"], "known" if ok else "unknown")
        document["quiz-next"].hidden = False

    for option in shuffle([correct, *wrong]):
        btn = html.BUTTON(option, type="button")
        btn.bind("click", lambda ev, b=btn, o=option: choose(b, o))
        buttons.append((btn, option))
        box <= btn
    update_progress()


def next_question(ev):
    state["index"] += 1
    show_quiz()


# Режим ауыстыру
def switch_mode(ev):
    btn = ev.currentTarget
    mode = btn.attrs["data-mode"]
    if mode == "quiz" and len(translations) < 4:
        window.alert(
            _("Тест үшін сөздікте кемінде 4 түрлі аударма болуы керек."))
        return
    for b in document.select("[data-mode]"):
        b.classList.toggle("active", b == btn)
    state.update(mode=mode, index=0, known=0)
    finish.hidden = True
    cards_mode.hidden = mode != "cards"
    quiz_mode.hidden = mode != "quiz"
    show_card() if mode == "cards" else show_quiz()


flashcard.bind("click", lambda ev: flashcard.classList.toggle("flipped"))
flashcard.bind("keydown", flip_on_key)
document["btn-known"].bind("click", lambda ev: answer_card(True))
document["btn-unknown"].bind("click", lambda ev: answer_card(False))
document["quiz-next"].bind("click", next_question)
for mode_btn in document.select("[data-mode]"):
    mode_btn.bind("click", switch_mode)

show_card()
