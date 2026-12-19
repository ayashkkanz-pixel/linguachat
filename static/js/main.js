// Жалпы скрипттер: мобильді мәзір және хабарландырулар
(function () {
  const toggle = document.querySelector("[data-nav-toggle]");
  const nav = document.querySelector("[data-nav]");
  if (toggle && nav) {
    toggle.addEventListener("click", () => nav.classList.toggle("open"));
  }
  const langMenu = document.querySelector("[data-lang-menu]");
  if (langMenu) {
    document.addEventListener("click", (e) => { if (!langMenu.contains(e.target)) langMenu.open = false; });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") langMenu.open = false; });
  }

  document.querySelectorAll("[data-toast]").forEach((toast) => {
    const close = () => toast.remove();
    toast.querySelector("[data-close]")?.addEventListener("click", close);
    setTimeout(close, 4500);
  });
})();

// CSRF токенін cookie-ден алу (fetch сұраныстары үшін)
window.getCookie = function (name) {
  const match = document.cookie.split("; ").find((row) => row.startsWith(name + "="));
  return match ? decodeURIComponent(match.split("=")[1]) : "";
};
