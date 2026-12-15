# Бейне қоңырау және экранды көрсету (WebRTC).
# Сигналдар (offer/answer/ice) чаттың WebSocket-і арқылы жүреді, бейне мен дыбыс браузерлер арасында тікелей.
from browser import aio, document, window

import chat
from i18n import gettext as _, interpolate
from main import first, json_script

RING_TIMEOUT = 45000

root = document["call-root"]
call_btn = document["call-btn"]
remote_video = document["call-remote"]
local_video = document["call-local"]
status_el = document["call-status"]
incoming = document["call-incoming"]
controls = document["call-controls"]
mic_btn = document["call-mic"]
cam_btn = document["call-cam"]
screen_btn = document["call-screen"]
partner = root.attrs["data-partner"]
ice_servers = json_script("ice-servers")
media_devices = window.navigator.mediaDevices if hasattr(
    window.navigator, "mediaDevices") else None
page_title = document.title

# state: idle | calling | ringing | connecting | active
call = {
    "state": "idle", "pc": None, "local": None, "screen_track": None,
    "pending_ice": [], "ring_timer": None, "clock_timer": None, "started_at": 0,
}

send = chat.send


def set_status(text):
    status_el.text = text


def show(mode):
    root.hidden = False
    document.body.classList.add("call-open")
    incoming.hidden = mode != "incoming"
    controls.hidden = mode == "incoming"


def show_message(text, hide_after):
    show("message")
    controls.hidden = True
    set_status(text)
    call["ring_timer"] = window.setTimeout(hide, hide_after)


async def get_media():
    if media_devices and hasattr(media_devices, "getUserMedia"):
        # камера болмаса — тек дыбыс, ол да болмаса — тек көру
        for constraints in ({"audio": True, "video": True}, {"audio": True}, {"video": True}):
            try:
                return await media_devices.getUserMedia(constraints)
            except Exception:
                pass  # келесі нұсқа
    return window.MediaStream.new()


def show_local():
    local = call["local"]
    local_video.srcObject = local
    local_video.hidden = not len(local.getVideoTracks())
    mic_btn.disabled = not len(local.getAudioTracks())
    cam_btn.disabled = not len(local.getVideoTracks())
    mic_btn.attrs["aria-pressed"] = "false"
    cam_btn.attrs["aria-pressed"] = "false"


def transceiver(kind):
    pc = call["pc"]
    return next((t for t in pc.getTransceivers() if t.receiver.track.kind == kind), None) if pc else None


def create_peer():
    pc = window.RTCPeerConnection.new({"iceServers": ice_servers})
    remote = window.MediaStream.new()
    remote_video.srcObject = remote

    def on_ice(ev):
        if ev.candidate:
            send({"type": "ice", "candidate": ev.candidate})

    def on_state(ev):
        if call["pc"] is not pc:
            return
        if pc.connectionState == "connected":
            set_active()
        if pc.connectionState == "failed":
            send({"type": "call-end"})
            finish(_("Байланыс орнамады. Желі тікелей қосылуға рұқсат бермеуі мүмкін."))

    pc.ontrack = lambda ev: remote.addTrack(ev.track)
    pc.onicecandidate = on_ice
    pc.onconnectionstatechange = on_state
    call["pc"] = pc


# Екі жақта да бір аудио және бір бейне арна болады; трек кейін replaceTrack арқылы ауыстырылады
def attach_local():
    local = call["local"]
    for t in call["pc"].getTransceivers():
        if t.receiver.track.kind == "video":
            track = call["screen_track"] or first(local.getVideoTracks())
        else:
            track = first(local.getAudioTracks())
        t.direction = "sendrecv"
        t.sender.replaceTrack(track)


async def flush_ice():
    for candidate in call["pending_ice"]:
        try:
            await call["pc"].addIceCandidate(candidate)
        except Exception:
            pass
    call["pending_ice"] = []


def set_active():
    if call["state"] == "active":
        return
    call["state"] = "active"
    window.clearTimeout(call["ring_timer"])
    root.classList.add("connected")
    screen_btn.disabled = False
    call["started_at"] = window.Date.now()

    def tick():
        s = int((window.Date.now() - call["started_at"]) // 1000)
        set_status(f"{partner} · {s // 60:02d}:{s % 60:02d}")

    tick()
    call["clock_timer"] = window.setInterval(tick, 1000)


def finish(message=None):
    window.clearTimeout(call["ring_timer"])
    window.clearInterval(call["clock_timer"])
    if call["screen_track"]:
        call["screen_track"].stop()
    if call["local"]:
        for track in call["local"].getTracks():
            track.stop()
    if call["pc"]:
        call["pc"].close()
    call.update(pc=None, local=None, screen_track=None,
                pending_ice=[], state="idle")
    document.title = page_title
    remote_video.srcObject = None
    local_video.srcObject = None
    root.classList.remove("connected", "sharing")
    screen_btn.attrs["aria-pressed"] = "false"
    screen_btn.text = _("Экранды көрсету")
    if not message:
        return hide()
    show_message(message, 2500)


def hide():
    if call["state"] != "idle":
        return
    root.hidden = True
    document.body.classList.remove("call-open")


async def start_call():
    if call["state"] != "idle":
        return
    if not send({"type": "call-invite"}):
        show_message(
            _("Қоңырау үшін онлайн режим (WebSocket) керек. Бетті жаңартып көріңіз."), 3000)
        return
    call["state"] = "calling"
    screen_btn.disabled = True
    show("controls")
    set_status(interpolate(
        _("%s есімді серіктеске қоңырау шалынуда…"), [partner]))
    local = await get_media()
    if call["state"] != "calling":
        for track in local.getTracks():
            track.stop()
        return
    call["local"] = local
    show_local()

    def no_answer():
        send({"type": "call-end"})
        finish(_("Жауап болмады."))

    call["ring_timer"] = window.setTimeout(no_answer, RING_TIMEOUT)


async def send_offer():
    call["state"] = "connecting"
    set_status(_("Қосылуда…"))
    create_peer()
    pc = call["pc"]
    pc.addTransceiver("audio")
    pc.addTransceiver("video")
    attach_local()
    await pc.setLocalDescription(await pc.createOffer())
    send({"type": "offer", "sdp": pc.localDescription})


async def accept_call():
    if call["state"] != "ringing":
        return
    window.clearTimeout(call["ring_timer"])
    call["state"] = "connecting"
    document.title = page_title
    screen_btn.disabled = True
    show("controls")
    set_status(_("Қосылуда…"))
    local = await get_media()
    if call["state"] != "connecting":
        for track in local.getTracks():
            track.stop()
        return
    call["local"] = local
    show_local()
    send({"type": "call-accept"})


async def on_offer(sdp):
    if call["state"] != "connecting" or not call["local"]:
        return
    create_peer()
    pc = call["pc"]
    await pc.setRemoteDescription(sdp)
    attach_local()
    await flush_ice()
    await pc.setLocalDescription(await pc.createAnswer())
    send({"type": "answer", "sdp": pc.localDescription})


def hang_up(ev=None):
    if call["state"] == "idle":
        return
    send(
        {"type": "call-decline" if call["state"] == "ringing" else "call-end"})
    finish()


async def toggle_screen():
    t = transceiver("video")
    if not t:
        return
    if call["screen_track"]:
        return stop_screen()
    try:
        stream = await media_devices.getDisplayMedia({"video": True})
    except Exception:
        return  # пайдаланушы терезені таңдамай жапты
    if not call["pc"]:
        for track in stream.getTracks():
            track.stop()
        return
    track = first(stream.getVideoTracks())
    # мәтін анық көрінуі үшін кадр жиілігінен гөрі сапа маңызды
    track.contentHint = "detail"
    track.onended = stop_screen  # браузердің «Тоқтату» батырмасы
    call["screen_track"] = track
    t.sender.replaceTrack(track)
    local_video.srcObject = stream
    local_video.hidden = False
    root.classList.add("sharing")
    screen_btn.attrs["aria-pressed"] = "true"
    screen_btn.text = _("Көрсетуді тоқтату")


def stop_screen(*_args):
    if not call["screen_track"]:
        return
    call["screen_track"].stop()
    call["screen_track"] = None
    t = transceiver("video")
    if t:
        t.sender.replaceTrack(
            first(call["local"].getVideoTracks()) if call["local"] else None)
    if call["local"]:
        show_local()
    root.classList.remove("sharing")
    screen_btn.attrs["aria-pressed"] = "false"
    screen_btn.text = _("Экранды көрсету")


def toggle_track(btn, tracks):
    off = btn.attrs.get("aria-pressed") != "true"
    for track in tracks:
        track.enabled = not off
    btn.attrs["aria-pressed"] = "true" if off else "false"


def local_tracks(kind):
    local = call["local"]
    if not local:
        return []
    return local.getAudioTracks() if kind == "audio" else local.getVideoTracks()


async def on_signal(data):
    kind = data["type"]
    state = call["state"]
    if kind == "call-invite":
        if state != "idle":
            send({"type": "call-decline", "busy": True})
            return
        call["state"] = "ringing"
        show("incoming")
        set_status(interpolate(_("%s қоңырау шалып жатыр"), [partner]))
        document.title = interpolate(_("Қоңырау: %s"), [partner])

        def missed():
            send({"type": "call-decline"})
            finish(_("Қабылданбаған қоңырау."))

        call["ring_timer"] = window.setTimeout(missed, RING_TIMEOUT)
    elif kind == "call-accept":
        if state == "calling" and call["local"]:
            window.clearTimeout(call["ring_timer"])
            await send_offer()
    elif kind == "call-decline":
        if state == "calling":
            finish(_("Серіктес қазір басқа қоңырауда.") if data.get(
                "busy") else _("Серіктес қоңырауды қабылдамады."))
    elif kind == "call-end":
        if state != "idle":
            finish(_("Қоңырау аяқталды."))
    elif kind == "offer":
        await on_offer(data["sdp"])
    elif kind == "answer":
        pc = call["pc"]
        if pc and not pc.currentRemoteDescription:
            await pc.setRemoteDescription(data["sdp"])
            await flush_ice()
    elif kind == "ice":
        pc = call["pc"]
        if pc and pc.remoteDescription:
            try:
                await pc.addIceCandidate(data["candidate"])
            except Exception:
                pass
        else:
            call["pending_ice"].append(data["candidate"])


def on_socket_closed():
    # сигнал арнасы үзілсе, қосылмаған қоңырау енді аяқталмайды
    if call["state"] not in ("idle", "active"):
        finish(_("Байланыс үзілді."))


def on_page_hide(ev):
    if call["state"] != "idle":
        send({"type": "call-end"})


if not hasattr(window, "RTCPeerConnection"):
    call_btn.hidden = True
else:
    screen_btn.hidden = not (media_devices and hasattr(
        media_devices, "getDisplayMedia"))
    chat.call_hooks.update(signal=lambda data: aio.run(
        on_signal(data)), socket_closed=on_socket_closed)
    call_btn.bind("click", lambda ev: aio.run(start_call()))
    document["call-accept"].bind("click", lambda ev: aio.run(accept_call()))
    document["call-decline"].bind("click", hang_up)
    document["call-end"].bind("click", hang_up)
    screen_btn.bind("click", lambda ev: aio.run(toggle_screen()))
    mic_btn.bind("click", lambda ev: toggle_track(
        mic_btn, local_tracks("audio")))
    cam_btn.bind("click", lambda ev: toggle_track(
        cam_btn, local_tracks("video")))
    window.addEventListener("pagehide", on_page_hide)
