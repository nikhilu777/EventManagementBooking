const root = document.documentElement;
const themeToggle = document.querySelector("#theme-toggle");
const mediaQuery = window.matchMedia("(prefers-color-scheme: dark)");

function applyTheme(theme) {
  if (theme === "dark") {
    root.dataset.theme = "dark";
  } else if (theme === "light") {
    root.dataset.theme = "light";
  } else {
    delete root.dataset.theme;
  }

  const activeTheme = root.dataset.theme || (mediaQuery.matches ? "dark" : "light");
  themeToggle?.setAttribute("aria-label", `Switch to ${activeTheme === "dark" ? "light" : "dark"} theme`);
  document.querySelector('meta[name="theme-color"]')?.setAttribute(
    "content",
    activeTheme === "dark" ? "#11111a" : "#f5f5f9"
  );
}

const savedTheme = localStorage.getItem("events_theme");
applyTheme(savedTheme || null);

themeToggle?.addEventListener("click", () => {
  const activeTheme = root.dataset.theme || (mediaQuery.matches ? "dark" : "light");
  const nextTheme = activeTheme === "dark" ? "light" : "dark";
  localStorage.setItem("events_theme", nextTheme);
  applyTheme(nextTheme);
});

export function showToast(message, type = "info", duration = 5000) {
  const stack = document.querySelector("#toast-stack");
  if (!stack) return;

  const toast = document.createElement("div");
  toast.className = "toast";
  toast.dataset.type = type;
  toast.setAttribute("role", type === "danger" ? "alert" : "status");

  const icon = document.createElement("span");
  icon.className = "toast__icon";
  icon.setAttribute("aria-hidden", "true");
  icon.textContent = type === "success" ? "✓" : type === "danger" ? "!" : "i";

  const text = document.createElement("span");
  text.className = "toast__message";
  text.textContent = message;

  const close = document.createElement("button");
  close.className = "toast__close";
  close.type = "button";
  close.setAttribute("aria-label", "Dismiss notification");
  close.textContent = "×";

  toast.append(icon, text, close);
  stack.append(toast);

  let timer = window.setTimeout(() => dismissToast(toast), duration);
  close.addEventListener("click", () => {
    window.clearTimeout(timer);
    dismissToast(toast);
  });
}

function dismissToast(toast) {
  if (!toast.isConnected) return;
  toast.classList.add("is-leaving");
  window.setTimeout(() => toast.remove(), 150);
}

export function openModal({ title, body, confirmText = "Confirm", cancelText = "Cancel", danger = false } = {}) {
  const existing = document.querySelector(".modal-shell");
  existing?.remove();

  const overlay = document.createElement("div");
  overlay.className = "modal-shell";
  overlay.setAttribute("role", "presentation");
  overlay.innerHTML = `
    <section class="modal-shell__card" role="dialog" aria-modal="true" aria-labelledby="reusable-modal-title">
      <header class="modal-shell__header">
        <h2 id="reusable-modal-title"></h2>
        <button class="toast__close" type="button" data-modal-close aria-label="Close dialog">×</button>
      </header>
      <div class="modal-shell__body"></div>
      <footer class="modal-shell__footer">
        <button class="btn btn-outline-secondary" type="button" data-modal-cancel></button>
        <button class="btn ${danger ? "btn-danger" : "btn-accent"}" type="button" data-modal-confirm></button>
      </footer>
    </section>`;

  overlay.querySelector("#reusable-modal-title").textContent = title || "Confirm";
  overlay.querySelector(".modal-shell__body").textContent = body || "";
  overlay.querySelector("[data-modal-cancel]").textContent = cancelText;
  overlay.querySelector("[data-modal-confirm]").textContent = confirmText;
  document.body.append(overlay);

  const result = new Promise((resolve) => {
    overlay.querySelector("[data-modal-close]").addEventListener("click", () => close(false));
    overlay.querySelector("[data-modal-cancel]").addEventListener("click", () => close(false));
    overlay.querySelector("[data-modal-confirm]").addEventListener("click", () => close(true));
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) close(false);
    });

    function close(value) {
      overlay.remove();
      resolve(value);
    }
  });

  overlay.querySelector("[data-modal-confirm]").focus();
  return result;
}

window.EventsUI = { showToast, openModal };
