function qs(name) {
  return new URLSearchParams(window.location.search).get(name);
}

const clientId = qs("client_id") || "default";

const chatEl = document.getElementById("chat");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("sendBtn");

const brandNameEl = document.getElementById("brandName");
const brandLogoEl = document.getElementById("brandLogo");
const tenantPillEl = document.getElementById("tenantPill");// -------------------------
// Theme toggle (light/dark)
// -------------------------
const THEME_KEY = "supportbot_theme"; // "dark" | "light"
const themeToggle = document.getElementById("themeToggle");
const themeIcon = document.getElementById("themeIcon");

function getSystemTheme() {
  return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

function applyTheme(theme) {
  // theme: "dark" | "light"
  document.documentElement.setAttribute("data-theme", theme);
  if (themeIcon) themeIcon.textContent = theme === "dark" ? "🌙" : "☀️";
}

function initTheme() {
  const saved = localStorage.getItem(THEME_KEY);
  if (saved === "dark" || saved === "light") {
    applyTheme(saved);
  } else {
    applyTheme(getSystemTheme());
  }
}

if (themeToggle) {
  themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") || getSystemTheme();
    const next = current === "dark" ? "light" : "dark";
    localStorage.setItem(THEME_KEY, next);
    applyTheme(next);
  });
}


function addMessage(role, text) {
  const row = document.createElement("div");
  row.className = `msgRow ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  row.appendChild(bubble);
  chatEl.appendChild(row);
  chatEl.scrollTop = chatEl.scrollHeight;
}

async function loadConfig() {
  tenantPillEl.textContent = `client: ${clientId}`;

  const res = await fetch(`/api/config?client_id=${encodeURIComponent(clientId)}`);
  const cfg = await res.json();

  brandNameEl.textContent = cfg.brand_name || "Support Assistant";

  // apply theme colors
  if (cfg.primary_color) document.documentElement.style.setProperty("--primary", cfg.primary_color);
  if (cfg.accent_color) document.documentElement.style.setProperty("--accent", cfg.accent_color);

  // logo
  if (cfg.logo_url) {
    brandLogoEl.src = cfg.logo_url;
    brandLogoEl.style.display = "block";
  }

  if (cfg.welcome_message) {
    addMessage("bot", cfg.welcome_message);
  } else {
    addMessage("bot", "Hi! How can I help you today?");
  }
}

async function sendMessage() {
  const text = (inputEl.value || "").trim();
  if (!text) return;

  inputEl.value = "";
  addMessage("user", text);

  try {
    const res = await fetch(`/api/chat?client_id=${encodeURIComponent(clientId)}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text })
    });

    const data = await res.json();
    if (!res.ok) {
      addMessage("bot", data.reply || "Something went wrong.");
      return;
    }
    addMessage("bot", data.reply || "…");
  } catch (err) {
    addMessage("bot", "Network error. Please try again.");
  }
}

sendBtn.addEventListener("click", sendMessage);
inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendMessage();
});

document.querySelectorAll(".hintBtn").forEach(btn => {
  btn.addEventListener("click", () => {
    inputEl.value = btn.dataset.text || "";
    inputEl.focus();
  });
});

initTheme();
loadConfig();
