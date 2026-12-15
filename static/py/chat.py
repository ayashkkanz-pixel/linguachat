# Нақты уақыттағы чат (WebSocket + резервтік polling), дауыстық хабарлама және белгіленген сөзді аудару
from browser import aio, document, html, window

import ai
from i18n import gettext as _, interpolate
from main import closest, csrf_headers, esc, fetch_json, parse_json

root = document["chat-root"]
me = int(root.attrs["data-user"])
msg_list = document["message-list"]
form = document["message-form"]
message_input = document["message-input"]
typing_el = document["typing"]

# call.py осында "signal" және "socket_closed" өңдегіштерін тіркейді
call_hooks = {}

state = {
    "socket": None,
    "last_id": int(root.attrs.get("data-last-id") or 0),
    "poll_timer": None,
    "reconnect_timer": None,
    "typing_timer": None,
    "last_typing_sent": 0,
}
_day_seps = msg_list.select(".day-sep[data-day]")
state["last_day"] = _day_seps[-1].attrs["data-day"] if _day_seps else None


def scroll_bottom():
    msg_list.scrollTop = msg_list.scrollHeight


def socket_open():
    sock = state["socket"]
    return sock is not None and sock.readyState == window.WebSocket.OPEN


def send(data):
    """Сокет ашық болса JSON жібереді; call.py сигнал жіберу үшін де қолданады."""
    if not socket_open():
        return False
    state["socket"].send(window.JSON.stringify(data))
    return True


def set_status(mode):
    document["conn-status"].className = "conn-dot" + \
        {"online": " on", "poll": " poll"}.get(mode, "")
    document["conn-text"].text = {
        "online": _("онлайн режим"),
        "poll": _("қалыпты режим"),
    }.get(mode, _("қосылуда…"))


def render(m):
    if msg_list.select_one(f'[data-id="{m["id"]}"]'):
        return
    empty = document.select_one("#chat-empty")
    if empty:
        empty.remove()
    if m.get("day") and m["day"] != state["last_day"]:
        sep = html.DIV(Class="day-sep")
        sep.attrs["data-day"] = m["day"]
        sep.html = f"<span>{esc(m['date'])}</span>"
        msg_list <= sep
        state["last_day"] = m["day"]
    div = html.DIV(Class="msg new" + (" mine" if m["author_id"] == me else ""))
    div.attrs["data-id"] = str(m["id"])
    if m.get("audio"):
        body = (
            f'<audio controls preload="metadata" src="{esc(m["audio"])}"></audio>'
            f'<span class="voice-len">{esc(m["duration"])}</span>'
        )
    else:
        body = f"<p>{esc(m['text'])}</p>"
    div.html = f'<div class="bubble">{body}<span class="time">{m["time"]}</span></div>'
    msg_list <= div
    state["last_id"] = max(state["last_id"], m["id"])
    scroll_bottom()


def mark_read():
    window.fetch(root.attrs["data-read-url"],
                 {"method": "POST", "headers": csrf_headers()}).catch(lambda e: None)


def show_typing(name):
    typing_el.text = "· " + interpolate(_("%s жазып жатыр…"), [name])
    window.clearTimeout(state["typing_timer"])
    state["typing_timer"] = window.setTimeout(
        lambda: setattr(typing_el, "text", ""), 2500)


# Резервтік режим: әр 3 секунд сайын жаңа хабарламаларды сұрау
async def poll():
    try:
        _res, data = await fetch_json(f"{root.attrs['data-poll-url']}?after={state['last_id']}")
    except Exception:
        return
    incoming = False
    for m in data.get("messages") or []:
        render(m)
        incoming = incoming or m["author_id"] != me
    if incoming:
        mark_read()


def start_polling():
    if not state["poll_timer"]:
        set_status("poll")
        state["poll_timer"] = window.setInterval(lambda: aio.run(poll()), 3000)


def stop_polling():
    window.clearInterval(state["poll_timer"])
    state["poll_timer"] = None


# WebSocket
def connect():
    protocol = "wss" if window.location.protocol == "https:" else "ws"
    try:
        sock = window.WebSocket.new(
            f"{protocol}://{window.location.host}/ws/chat/{root.attrs['data-conversation']}/")
    except Exception:
        start_polling()
        return
    state["socket"] = sock

    def on_open(ev):
        stop_polling()
        set_status("online")
        aio.run(poll())  # үзіліс кезінде келген хабарламаларды алу

    def on_message(ev):
        data = parse_json(ev.data)
        if data["type"] == "message":
            render(data["message"])
            if data["message"]["author_id"] != me:
                typing_el.text = ""
                mark_read()
        elif data["type"] == "typing":
            show_typing(data["username"])
        elif "signal" in call_hooks:
            call_hooks["signal"](data)

    def on_close(ev):
        if "socket_closed" in call_hooks:
            call_hooks["socket_closed"]()
        start_polling()
        window.clearTimeout(state["reconnect_timer"])
        state["reconnect_timer"] = window.setTimeout(connect, 5000)

    sock.onopen = on_open
    sock.onmessage = on_message
    sock.onclose = on_close


# Хабарлама жіберу
def on_submit(ev):
    text = message_input.value.strip()
    if not text:
        ev.preventDefault()
        return
    if send({"type": "message", "text": text}):
        ev.preventDefault()
        message_input.value = ""
        message_input.style.height = ""
        message_input.focus()
    # WebSocket жоқ болса — форма қалыпты POST арқылы жіберіледі


def on_key(ev):
    if ev.key == "Enter" and not ev.shiftKey:
        ev.preventDefault()
        form.requestSubmit()


def on_input(ev):
    message_input.style.height = "auto"
    message_input.style.height = f"{min(message_input.scrollHeight, 140)}px"
    now = window.Date.now()
    if socket_open() and now - state["last_typing_sent"] > 1500:
        send({"type": "typing"})
        state["last_typing_sent"] = now


form.bind("submit", on_submit)
message_input.bind("keydown", on_key)
message_input.bind("input", on_input)


# Дауыстық хабарлама: бір басу — жазу, екінші басу — тоқтатып жіберу
voice_btn = document["voice-btn"]
voice = {"recorder": None, "started_at": 0}
if hasattr(window, "MediaRecorder") and hasattr(window.navigator, "mediaDevices"):
    voice_btn.hidden = False


def set_recording(on):
    voice_btn.attrs["aria-pressed"] = "true" if on else "false"
    voice_btn.classList.toggle("recording", on)
    voice_btn.text = _("Тоқтату және жіберу") if on else _("Дауыс")


async def upload_voice(blob, seconds):
    fd = window.FormData.new()
    fd.append("audio", blob, "voice")
    fd.append("duration", seconds)
    voice_btn.disabled = True
    try:
        res, data = await fetch_json(root.attrs["data-voice-url"], "POST", fd, csrf_headers())
        if res.ok and data.get("message"):
            render(data["message"])
        else:
            window.alert(data.get("error") or _(
                "Дауыстық хабарламаны жіберу мүмкін болмады."))
    except Exception:
        window.alert(_("Дауыстық хабарламаны жіберу мүмкін болмады."))
    finally:
        voice_btn.disabled = False


async def toggle_recording():
    if voice["recorder"]:
        voice["recorder"].stop()
        return
    try:
        stream = await window.navigator.mediaDevices.getUserMedia({"audio": True})
    except Exception:
        window.alert(_("Микрофонға рұқсат берілмеді."))
        return
    chunks = []
    recorder = window.MediaRecorder.new(stream)

    def on_stop(ev):
        for track in stream.getTracks():
            track.stop()
        mime = (recorder.mimeType or "audio/webm").split(";")[0]
        voice["recorder"] = None
        set_recording(False)
        blob = window.Blob.new(chunks, {"type": mime})
        if blob.size:
            aio.run(upload_voice(
                blob, (window.Date.now() - voice["started_at"]) / 1000))

    recorder.ondataavailable = lambda ev: chunks.append(ev.data)
    recorder.onstop = on_stop
    voice["recorder"] = recorder
    recorder.start()
    voice["started_at"] = window.Date.now()
    set_recording(True)


voice_btn.bind("click", lambda ev: aio.run(toggle_recording()))


# Хабарламадағы сөзді белгілеп, AI арқылы аудару
sel_btn = document["selection-btn"]
selection = {"text": "", "context": "", "timer": None}


def hide_sel_btn(*_):
    sel_btn.hidden = True


def check_selection():
    sel = window.getSelection()
    text = sel.toString().strip() if sel else ""
    if not text or len(text) > 80 or not sel.rangeCount:
        return hide_sel_btn()
    node = sel.anchorNode
    if node and node.nodeType != 1:
        node = node.parentElement
    bubble = closest(node, ".bubble") if node else None
    if not bubble or not msg_list.contains(bubble):
        return hide_sel_btn()
    paragraph = bubble.select_one("p")
    selection["text"] = text
    selection["context"] = paragraph.innerText if paragraph else ""
    rect = sel.getRangeAt(0).getBoundingClientRect()
    box = root.getBoundingClientRect()
    sel_btn.style.top = f"{rect.top - box.top - 44}px"
    sel_btn.style.left = f"{max(8, min(rect.left - box.left + rect.width / 2 - 100, box.width - 220))}px"
    sel_btn.hidden = False


def on_selection_change(ev):
    window.clearTimeout(selection["timer"])
    selection["timer"] = window.setTimeout(check_selection, 200)


def translate_selection(ev):
    hide_sel_btn()
    if selection["text"]:
        ai.open_dialog(selection["text"], context=selection["context"])


document.bind("selectionchange", on_selection_change)
# белгілеу жоғалмауы үшін
sel_btn.bind("mousedown", lambda ev: ev.preventDefault())
sel_btn.bind("click", translate_selection)
msg_list.bind("scroll", hide_sel_btn)

scroll_bottom()
message_input.focus()
connect()
