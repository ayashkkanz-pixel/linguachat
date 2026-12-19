// Бейне қоңырау және экранды көрсету (WebRTC).
// Сигналдар (offer/answer/ice) чаттың WebSocket-і арқылы жүреді, бейне мен дыбыс браузерлер арасында тікелей.
(function () {
  const root = document.getElementById("call-root");
  const callBtn = document.getElementById("call-btn");
  if (!root || !callBtn) return;
  if (!window.RTCPeerConnection) {
    callBtn.hidden = true;
    return;
  }

  const iceServers = JSON.parse(document.getElementById("ice-servers").textContent);
  const partner = root.dataset.partner;
  const remoteVideo = document.getElementById("call-remote");
  const localVideo = document.getElementById("call-local");
  const statusEl = document.getElementById("call-status");
  const incoming = document.getElementById("call-incoming");
  const controls = document.getElementById("call-controls");
  const micBtn = document.getElementById("call-mic");
  const camBtn = document.getElementById("call-cam");
  const screenBtn = document.getElementById("call-screen");
  const canShareScreen = !!navigator.mediaDevices?.getDisplayMedia;
  screenBtn.hidden = !canShareScreen;

  const RING_TIMEOUT = 45000;
  let state = "idle"; // idle | calling | ringing | connecting | active
  let pc = null;
  let local = null;
  let screenTrack = null;
  let pendingIce = [];
  let ringTimer = null;
  let clockTimer = null;
  let startedAt = 0;
  const pageTitle = document.title;

  const send = (data) => window.LinguaChat?.send(data);

  function setStatus(text) { statusEl.textContent = text; }

  function show(mode) {
    root.hidden = false;
    document.body.classList.add("call-open");
    incoming.hidden = mode !== "incoming";
    controls.hidden = mode === "incoming";
  }

  async function getMedia() {
    if (!navigator.mediaDevices?.getUserMedia) return new MediaStream();
    // камера болмаса — тек дыбыс, ол да болмаса — тек көру
    for (const constraints of [{ audio: true, video: true }, { audio: true }, { video: true }]) {
      try {
        return await navigator.mediaDevices.getUserMedia(constraints);
      } catch (e) { /* келесі нұсқа */ }
    }
    return new MediaStream();
  }

  function showLocal() {
    localVideo.srcObject = local;
    localVideo.hidden = !local.getVideoTracks().length;
    micBtn.disabled = !local.getAudioTracks().length;
    camBtn.disabled = !local.getVideoTracks().length;
    micBtn.setAttribute("aria-pressed", "false");
    camBtn.setAttribute("aria-pressed", "false");
  }

  const transceiver = (kind) => pc?.getTransceivers().find((t) => t.receiver.track.kind === kind);

  function createPeer() {
    pc = new RTCPeerConnection({ iceServers });
    const remote = new MediaStream();
    remoteVideo.srcObject = remote;
    pc.ontrack = (e) => remote.addTrack(e.track);
    pc.onicecandidate = (e) => { if (e.candidate) send({ type: "ice", candidate: e.candidate }); };
    pc.onconnectionstatechange = () => {
      if (!pc) return;
      if (pc.connectionState === "connected") setActive();
      if (pc.connectionState === "failed") {
        send({ type: "call-end" });
        finish(gettext("Байланыс орнамады. Желі тікелей қосылуға рұқсат бермеуі мүмкін."));
      }
    };
  }

  // Екі жақта да бір аудио және бір бейне арна болады; трек кейін replaceTrack арқылы ауыстырылады
  function attachLocal() {
    for (const t of pc.getTransceivers()) {
      const kind = t.receiver.track.kind;
      const track = kind === "video" ? screenTrack || local.getVideoTracks()[0] : local.getAudioTracks()[0];
      t.direction = "sendrecv";
      t.sender.replaceTrack(track || null);
    }
  }

  async function flushIce() {
    for (const c of pendingIce) await pc.addIceCandidate(c).catch(() => {});
    pendingIce = [];
  }

  function setActive() {
    if (state === "active") return;
    state = "active";
    clearTimeout(ringTimer);
    root.classList.add("connected");
    screenBtn.disabled = false;
    startedAt = Date.now();
    const tick = () => {
      const s = Math.floor((Date.now() - startedAt) / 1000);
      setStatus(`${partner} · ${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`);
    };
    tick();
    clockTimer = setInterval(tick, 1000);
  }

  function finish(message) {
    clearTimeout(ringTimer);
    clearInterval(clockTimer);
    screenTrack?.stop();
    local?.getTracks().forEach((t) => t.stop());
    pc?.close();
    pc = null;
    local = null;
    screenTrack = null;
    pendingIce = [];
    state = "idle";
    document.title = pageTitle;
    remoteVideo.srcObject = null;
    localVideo.srcObject = null;
    root.classList.remove("connected", "sharing");
    screenBtn.setAttribute("aria-pressed", "false");
    screenBtn.textContent = gettext("Экранды көрсету");
    if (!message) return hide();
    show("message");
    controls.hidden = true;
    setStatus(message);
    ringTimer = setTimeout(hide, 2500);
  }

  function hide() {
    if (state !== "idle") return;
    root.hidden = true;
    document.body.classList.remove("call-open");
  }

  async function startCall() {
    if (state !== "idle") return;
    if (!send({ type: "call-invite" })) {
      show("message");
      controls.hidden = true;
      setStatus(gettext("Қоңырау үшін онлайн режим (WebSocket) керек. Бетті жаңартып көріңіз."));
      ringTimer = setTimeout(hide, 3000);
      return;
    }
    state = "calling";
    screenBtn.disabled = true;
    show("controls");
    setStatus(interpolate(gettext("%s есімді серіктеске қоңырау шалынуда…"), [partner]));
    local = await getMedia();
    if (state !== "calling") return local.getTracks().forEach((t) => t.stop());
    showLocal();
    ringTimer = setTimeout(() => {
      send({ type: "call-end" });
      finish(gettext("Жауап болмады."));
    }, RING_TIMEOUT);
  }

  async function sendOffer() {
    state = "connecting";
    setStatus(gettext("Қосылуда…"));
    createPeer();
    pc.addTransceiver("audio");
    pc.addTransceiver("video");
    attachLocal();
    await pc.setLocalDescription(await pc.createOffer());
    send({ type: "offer", sdp: pc.localDescription });
  }

  async function acceptCall() {
    if (state !== "ringing") return;
    clearTimeout(ringTimer);
    state = "connecting";
    document.title = pageTitle;
    screenBtn.disabled = true;
    show("controls");
    setStatus(gettext("Қосылуда…"));
    local = await getMedia();
    if (state !== "connecting") return local.getTracks().forEach((t) => t.stop());
    showLocal();
    send({ type: "call-accept" });
  }

  async function onOffer(sdp) {
    if (state !== "connecting" || !local) return;
    createPeer();
    await pc.setRemoteDescription(sdp);
    attachLocal();
    await flushIce();
    await pc.setLocalDescription(await pc.createAnswer());
    send({ type: "answer", sdp: pc.localDescription });
  }

  function hangUp() {
    if (state === "idle") return;
    send({ type: state === "ringing" ? "call-decline" : "call-end" });
    finish();
  }

  async function toggleScreen() {
    const sender = transceiver("video")?.sender;
    if (!sender) return;
    if (screenTrack) return stopScreen();
    let stream;
    try {
      stream = await navigator.mediaDevices.getDisplayMedia({ video: true });
    } catch (e) {
      return; // пайдаланушы терезені таңдамай жапты
    }
    if (!pc) return stream.getTracks().forEach((t) => t.stop());
    screenTrack = stream.getVideoTracks()[0];
    screenTrack.contentHint = "detail"; // мәтін анық көрінуі үшін кадр жиілігінен гөрі сапа маңызды
    screenTrack.onended = stopScreen; // браузердің «Тоқтату» батырмасы
    sender.replaceTrack(screenTrack);
    localVideo.srcObject = stream;
    localVideo.hidden = false;
    root.classList.add("sharing");
    screenBtn.setAttribute("aria-pressed", "true");
    screenBtn.textContent = gettext("Көрсетуді тоқтату");
  }

  function stopScreen() {
    if (!screenTrack) return;
    screenTrack.stop();
    screenTrack = null;
    transceiver("video")?.sender.replaceTrack(local?.getVideoTracks()[0] || null);
    if (local) showLocal();
    root.classList.remove("sharing");
    screenBtn.setAttribute("aria-pressed", "false");
    screenBtn.textContent = gettext("Экранды көрсету");
  }

  function toggleTrack(btn, tracks) {
    const off = btn.getAttribute("aria-pressed") !== "true";
    tracks.forEach((t) => (t.enabled = !off));
    btn.setAttribute("aria-pressed", String(off));
  }

  window.LinguaCall = {
    async onSignal(data) {
      switch (data.type) {
        case "call-invite":
          if (state !== "idle") {
            send({ type: "call-decline", busy: true });
            return;
          }
          state = "ringing";
          show("incoming");
          setStatus(interpolate(gettext("%s қоңырау шалып жатыр"), [partner]));
          document.title = interpolate(gettext("Қоңырау: %s"), [partner]);
          ringTimer = setTimeout(() => {
            send({ type: "call-decline" });
            finish(gettext("Қабылданбаған қоңырау."));
          }, RING_TIMEOUT);
          break;
        case "call-accept":
          if (state === "calling" && local) {
            clearTimeout(ringTimer);
            await sendOffer();
          }
          break;
        case "call-decline":
          if (state === "calling") {
            finish(data.busy ? gettext("Серіктес қазір басқа қоңырауда.") : gettext("Серіктес қоңырауды қабылдамады."));
          }
          break;
        case "call-end":
          if (state !== "idle") finish(gettext("Қоңырау аяқталды."));
          break;
        case "offer":
          await onOffer(data.sdp);
          break;
        case "answer":
          if (pc && !pc.currentRemoteDescription) {
            await pc.setRemoteDescription(data.sdp);
            await flushIce();
          }
          break;
        case "ice":
          if (pc?.remoteDescription) await pc.addIceCandidate(data.candidate).catch(() => {});
          else pendingIce.push(data.candidate);
          break;
      }
    },
    onSocketClosed() {
      // сигнал арнасы үзілсе, қосылмаған қоңырау енді аяқталмайды
      if (state !== "idle" && state !== "active") finish(gettext("Байланыс үзілді."));
    },
  };

  callBtn.addEventListener("click", startCall);
  document.getElementById("call-accept").addEventListener("click", acceptCall);
  document.getElementById("call-decline").addEventListener("click", hangUp);
  document.getElementById("call-end").addEventListener("click", hangUp);
  screenBtn.addEventListener("click", toggleScreen);
  micBtn.addEventListener("click", () => toggleTrack(micBtn, local?.getAudioTracks() || []));
  camBtn.addEventListener("click", () => toggleTrack(camBtn, local?.getVideoTracks() || []));
  window.addEventListener("pagehide", () => { if (state !== "idle") send({ type: "call-end" }); });
})();
