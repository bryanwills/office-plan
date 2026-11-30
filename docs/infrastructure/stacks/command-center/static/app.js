const CARE_TYPES = ["water", "food", "bathroom", "break", "meds"];
const PRESETS = [25, 50, 90];

function fmtAgo(iso) {
  if (!iso) return "never";
  const then = new Date(iso);
  const min = Math.floor((Date.now() - then.getTime()) / 60000);
  if (min < 1) return "just now";
  if (min < 60) return `${min}m ago`;
  const h = Math.floor(min / 60);
  const m = min % 60;
  return m ? `${h}h ${m}m ago` : `${h}h ago`;
}

function careClass(type, last, settings) {
  const key = `${type}_min`;
  const interval = type === "meds" ? 480 : settings[key] || 60;
  if (!last) return "danger";
  const min = Math.floor((Date.now() - new Date(last).getTime()) / 60000);
  if (min >= interval) return "danger";
  if (min >= interval * 0.7) return "warn";
  return "ok";
}

function localTime(d) {
  if (!d) return "";
  try {
    return new Date(d).toLocaleString(undefined, {
      weekday: "short",
      hour: "numeric",
      minute: "2-digit",
    });
  } catch {
    return d;
  }
}

function updateClock() {
  const now = new Date();
  const el = document.getElementById("core-time");
  const dateEl = document.getElementById("core-date");
  if (el) {
    el.textContent = now.toLocaleTimeString(undefined, {
      hour: "numeric",
      minute: "2-digit",
      second: "2-digit",
    });
  }
  if (dateEl) {
    dateEl.textContent = now.toLocaleDateString(undefined, {
      weekday: "long",
      month: "long",
      day: "numeric",
    });
  }
  const start = new Date(now);
  start.setHours(0, 0, 0, 0);
  const end = new Date(now);
  end.setHours(23, 59, 59, 999);
  const pct = ((now - start) / (end - start)) * 100;
  const bar = document.getElementById("day-progress");
  if (bar) bar.style.width = `${pct}%`;
}

async function postCare(type) {
  await fetch("/api/care", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ type, source: "web" }),
  });
  await refreshSummary();
}

async function postFocus(action, subject, budgetMin) {
  const body = { action, source: "web" };
  if (action === "start") {
    body.subject = subject;
    body.budget_min = budgetMin;
  }
  await fetch("/api/focus", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  await refreshSummary();
}

let careSettings = {
  water_min: 75,
  food_min: 240,
  bathroom_min: 150,
  break_min: 50,
};

async function loadCareSettings() {
  try {
    const r = await fetch("/api/care/settings");
    careSettings = await r.json();
  } catch {
    /* defaults */
  }
}

function renderSummary(data) {
  document.getElementById("greeting").textContent = data.greeting || "";
  const settings = careSettings;

  const careHost = document.getElementById("care-buttons");
  careHost.innerHTML = "";
  const labels = {
    water: "Water",
    food: "Food",
    bathroom: "Bathroom",
    break: "Break",
    meds: "Meds",
  };
  for (const t of CARE_TYPES) {
    const last = data.care?.last?.[t];
    const btn = document.createElement("button");
    btn.className = `care-btn ${careClass(t, last, settings)}`;
    btn.type = "button";
    btn.innerHTML = `${labels[t]}<span class="care-last">last: ${fmtAgo(last)}</span>`;
    btn.addEventListener("click", () => postCare(t));
    careHost.appendChild(btn);
  }

  const focus = data.focus?.active;
  const focusEl = document.getElementById("focus-active");
  if (focus) {
    const pct = Math.min(100, (focus.elapsed_min / focus.budget_min) * 100);
    focusEl.innerHTML = `<strong>${focus.subject}</strong><div class="focus-ring">${focus.elapsed_min}/${focus.budget_min}m</div>`;
  } else {
    focusEl.textContent = "No active session";
  }

  const todayEl = document.getElementById("focus-today");
  todayEl.innerHTML = "";
  for (const row of data.focus?.today || []) {
    const li = document.createElement("li");
    li.textContent = `${row.subject}: ${row.minutes} min`;
    todayEl.appendChild(li);
  }

  const cal = document.getElementById("calendar-list");
  cal.innerHTML = "";
  for (const ev of data.calendar || []) {
    const li = document.createElement("li");
    li.textContent = `${ev.all_day ? new Date(ev.start).toLocaleDateString(undefined, { weekday: "short" }) + " (all day)" : localTime(ev.start)} - ${ev.title}`;
    cal.appendChild(li);
  }

  const tasks = document.getElementById("tasks-list");
  tasks.innerHTML = "";
  for (const t of data.tasks || []) {
    const li = document.createElement("li");
    li.textContent = t.due ? `${t.title} (due ${localTime(t.due)})` : t.title;
    tasks.appendChild(li);
  }

  const emailEl = document.getElementById("email-block");
  if (data.email) {
    emailEl.innerHTML = `<strong>${data.email.unread}</strong> unread<ul class="list-compact" id="email-top"></ul>`;
    const ul = emailEl.querySelector("#email-top");
    for (const m of data.email.top || []) {
      const li = document.createElement("li");
      li.textContent = `${m.from}: ${m.subject}`;
      ul.appendChild(li);
    }
  } else {
    emailEl.textContent = "Email unavailable";
  }

  const fin = document.getElementById("finances");
  if (data.finances) {
    fin.classList.add("finances-blur");
    if (!fin.dataset.revealed) {
      fin.onclick = () => {
        fin.classList.add("revealed");
        fin.dataset.revealed = "1";
      };
    }
    fin.textContent = `Total: $${Number(data.finances.total).toLocaleString()} ${data.finances.currency}`;
  } else {
    fin.textContent = "Finances not configured";
    fin.classList.remove("finances-blur");
  }

  const grid = document.getElementById("services-grid");
  grid.innerHTML = "";
  for (const s of data.services || []) {
    const div = document.createElement("div");
    div.className = "svc";
    div.innerHTML = `<span class="dot ${s.status}"></span>${s.name}`;
    grid.appendChild(div);
  }

  const ai = document.getElementById("ai-panel");
  const models = (data.ai?.models_loaded || [])
    .map((m) => `${m.name} (${m.vram_gb} GB VRAM)`)
    .join(", ");
  ai.textContent = `Ollama: ${data.ai?.ollama_up ? "up" : "down"}. Kokoro: ${data.ai?.kokoro_up ? "up" : "down"}. SearXNG: ${data.ai?.searxng_up ? "up" : "down"}. Loaded: ${models || "none"}`;

  const w = document.getElementById("weather");
  if (data.weather) {
    w.textContent = `${data.weather.place}: ${data.weather.temp_f}°F (feels ${data.weather.feels_f}°F), ${data.weather.summary}. High ${data.weather.high_f} / Low ${data.weather.low_f}. Precip ${data.weather.precip_pct}%.`;
  } else {
    w.textContent = "Weather unavailable";
  }

  const alerts = document.getElementById("alerts");
  alerts.innerHTML = "";
  for (const a of data.alerts || []) {
    const div = document.createElement("div");
    div.className = `alert ${a.level}`;
    div.textContent = a.message;
    alerts.appendChild(div);
  }
  for (const d of data.care?.due || []) {
    const div = document.createElement("div");
    div.className = "alert warn";
    div.textContent = d.message;
    alerts.appendChild(div);
  }
}

async function refreshSummary() {
  try {
    const r = await fetch("/api/summary");
    const data = await r.json();
    renderSummary(data);
  } catch (e) {
    console.error(e);
  }
}

function setupFocus() {
  const subj = document.getElementById("focus-subject");
  const row = document.getElementById("focus-presets");
  PRESETS.forEach((m) => {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = `${m}m`;
    b.addEventListener("click", () => {
      const s = subj.value.trim() || "Focus";
      postFocus("start", s, m);
    });
    row.appendChild(b);
  });
  document.getElementById("focus-stop")?.addEventListener("click", () => postFocus("stop"));
}

function setupBrief() {
  document.getElementById("brief-btn")?.addEventListener("click", async () => {
    const audio = new Audio("/api/brief.mp3?" + Date.now());
    audio.play().catch(() => alert("Could not play brief audio"));
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  updateClock();
  setInterval(updateClock, 1000);
  setupFocus();
  setupBrief();
  await loadCareSettings();
  refreshSummary();
  setInterval(refreshSummary, 30000);
});