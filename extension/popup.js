// Popup wiring: render session health, export on click.

import { readCookies, TRACKED } from "./lib/cookies.js";
import { build, filename, isExportable, status } from "./lib/session.js";
import { downloadJson } from "./lib/download.js";

const exportButton = document.getElementById("export");
const messageEl = document.getElementById("message");

function renderBadges(flags) {
  for (const name of TRACKED) {
    const el = document.getElementById(`badge-${name}`);
    el.textContent = flags[name] ? "OK" : "Missing";
    el.className = `badge ${flags[name] ? "badge-ok" : "badge-missing"}`;
  }
}

function setMessage(text, kind = "") {
  messageEl.textContent = text;
  messageEl.className = kind;
}

async function refresh() {
  const cookies = await readCookies();
  renderBadges(status(cookies));
  exportButton.disabled = !isExportable(cookies);
  return cookies;
}

exportButton.addEventListener("click", async () => {
  const cookies = await refresh();
  if (!isExportable(cookies)) {
    setMessage("No sessionid — log in to TikTok first.", "error");
    return;
  }
  const name = filename(cookies);
  downloadJson(build(cookies), name);
  setMessage(`Downloaded ${name}`, "success");
});

refresh();
