// Нақты уақыттағы чат (WebSocket + резервтік polling)
(function () {
  const root = document.getElementById("chat-root");
  if (!root) return;

  const conversationId = root.dataset.conversation;
  const me = parseInt(root.dataset.user, 10);
  const pollUrl = root.dataset.pollUrl;
  const readUrl = root.dataset.readUrl;
  let lastId = parseInt(root.dataset.lastId || "0", 10);

  const list = document.getElementById("message-list");
  const form = document.getElementById("message-form");
  const input = document.getElementById("message-input");
  const statusDot = document.getElementById("conn-status");
  const statusText = document.getElementById("conn-text");
  const typingEl = document.getElementById("typing");

  let socket = null;
  let pollTimer = null;
  let reconnectTimer = null;
  let typingTimer = null;
  let lastTypingSent = 0;
  let lastDay = (() => {
    const seps = list.querySelectorAll(".day-sep[data-day]");
    return seps.length ? seps[seps.length - 1].dataset.day : null;
  })();

  const escapeHtml = (s) =>
    s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const scrollBottom = () => { list.scrollTop = list.scrollHeight; };

  function setStatus(mode) {
    statusDot.className = "conn-dot" + (mode === "online" ? " on" : mode === "poll" ? " poll" : "");
    statusText.textContent =
      mode === "online" ? gettext("онлайн режим") : mode === "poll" ? gettext("қалыпты режим") : gettext("қосылуда…");
  }

  function render(m) {
    if (list.querySelector(`[data-id="${m.id}"]`)) return;
    document.getElementById("chat-empty")?.remove();
    if (m.day && m.day !== lastDay) {
      const sep = document.createElement("div");
      sep.className = "day-sep";
      sep.dataset.day = m.day;
      sep.innerHTML = `<span>${escapeHtml(m.date)}</span>`;
      list.appendChild(sep);
      lastDay = m.day;
    }
    const div = document.createElement("div");
    div.className = "msg new" + (m.author_id === me ? " mine" : "");
    div.dataset.id = m.id;
    div.innerHTML = `<div class="bubble"><p>${escapeHtml(m.text)}</p><span class="time">${m.time}</span></div>`;
    list.appendChild(div);
    if (m.id > lastId) lastId = m.id;
    scrollBottom();
  }

  function markRead() {
    fetch(readUrl, { method: "POST", headers: { "X-CSRFToken": window.getCookie("csrftoken") } }).catch(() => {});
  }

  function showTyping(name) {
    typingEl.textContent = "· " + interpolate(gettext("%s жазып жатыр…"), [name]);
    clearTimeout(typingTimer);
    typingTimer = setTimeout(() => (typingEl.textContent = ""), 2500);
  }

  // Резервтік режим: әр 3 секунд сайын жаңа хабарламаларды сұрау
  function poll() {
    fetch(`${pollUrl}?after=${lastId}`)
      .then((r) => r.json())
      .then((data) => {
        let incoming = false;
        data.messages.forEach((m) => { render(m); if (m.author_id !== me) incoming = true; });
        if (incoming) markRead();
      })
      .catch(() => {});
  }
  function startPolling() {
    if (!pollTimer) { setStatus("poll"); pollTimer = setInterval(poll, 3000); }
  }
  function stopPolling() {
    clearInterval(pollTimer);
    pollTimer = null;
  }

  // WebSocket
  function connect() {
    const protocol = location.protocol === "https:" ? "wss" : "ws";
    try {
      socket = new WebSocket(`${protocol}://${location.host}/ws/chat/${conversationId}/`);
    } catch (e) {
      startPolling();
      return;
    }
    socket.onopen = () => {
      stopPolling();
      setStatus("online");
      poll(); // үзіліс кезінде келген хабарламаларды алу
    };
    socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "message") {
        render(data.message);
        if (data.message.author_id !== me) {
          typingEl.textContent = "";
          markRead();
        }
      } else if (data.type === "typing") {
        showTyping(data.username);
      } else if (window.LinguaCall) {
        window.LinguaCall.onSignal(data);
      }
    };
    socket.onclose = () => {
      window.LinguaCall?.onSocketClosed();
      startPolling();
      clearTimeout(reconnectTimer);
      reconnectTimer = setTimeout(connect, 5000);
    };
  }

  // Хабарлама жіберу
  form.addEventListener("submit", (e) => {
    const text = input.value.trim();
    if (!text) { e.preventDefault(); return; }
    if (socket && socket.readyState === WebSocket.OPEN) {
      e.preventDefault();
      socket.send(JSON.stringify({ type: "message", text }));
      input.value = "";
      input.style.height = "";
      input.focus();
    }
    // WebSocket жоқ болса — форма қалыпты POST арқылы жіберіледі
  });

  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      form.requestSubmit();
    }
  });

  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 140) + "px";
    const now = Date.now();
    if (socket && socket.readyState === WebSocket.OPEN && now - lastTypingSent > 1500) {
      socket.send(JSON.stringify({ type: "typing" }));
      lastTypingSent = now;
    }
  });

  // Хабарламадағы сөзді белгілеп, AI арқылы аудару
  const selBtn = document.getElementById("selection-btn");
  let selected = { text: "", context: "" };
  let selTimer = null;

  function hideSelBtn() { selBtn.hidden = true; }

  document.addEventListener("selectionchange", () => {
    clearTimeout(selTimer);
    selTimer = setTimeout(() => {
      const sel = window.getSelection();
      const text = sel ? sel.toString().trim() : "";
      if (!text || text.length > 80 || !sel.rangeCount) return hideSelBtn();
      const node = sel.anchorNode && (sel.anchorNode.nodeType === 1 ? sel.anchorNode : sel.anchorNode.parentElement);
      const bubble = node && node.closest ? node.closest(".bubble") : null;
      if (!bubble || !list.contains(bubble)) return hideSelBtn();
      selected = { text, context: bubble.querySelector("p")?.innerText || "" };
      const rect = sel.getRangeAt(0).getBoundingClientRect();
      const box = root.getBoundingClientRect();
      selBtn.style.top = `${rect.top - box.top - 44}px`;
      selBtn.style.left = `${Math.max(8, Math.min(rect.left - box.left + rect.width / 2 - 100, box.width - 220))}px`;
      selBtn.hidden = false;
    }, 200);
  });

  selBtn.addEventListener("mousedown", (e) => e.preventDefault()); // белгілеу жоғалмауы үшін
  selBtn.addEventListener("click", () => {
    hideSelBtn();
    if (window.LinguaAI && selected.text) {
      window.LinguaAI.openDialog(selected.text, { context: selected.context });
    }
  });
  list.addEventListener("scroll", hideSelBtn);

  // call.js осы арқылы сигнал жібереді
  window.LinguaChat = {
    send(data) {
      if (!socket || socket.readyState !== WebSocket.OPEN) return false;
      socket.send(JSON.stringify(data));
      return true;
    },
  };

  scrollBottom();
  input.focus();
  connect();
})();
