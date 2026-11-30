function formatClock() {
  const now = new Date();
  const clock = document.getElementById("wall-clock");
  const sub = document.getElementById("wall-date");
  if (clock) {
    clock.textContent = now.toLocaleTimeString(undefined, {
      hour: "numeric",
      minute: "2-digit",
    });
  }
  if (sub) {
    sub.textContent = now.toLocaleDateString(undefined, {
      weekday: "long",
      month: "long",
      day: "numeric",
    });
  }
}

async function refreshWall() {
  try {
    const r = await fetch("/api/wall");
    const data = await r.json();
    const ev = data.next_event;
    const evEl = document.getElementById("wall-next");
    if (ev) {
      const t = ev.all_day ? new Date(ev.start).toLocaleDateString(undefined, { weekday: "long" }) + ", all day" : new Date(ev.start).toLocaleString(undefined, {
        hour: "numeric",
        minute: "2-digit",
      });
      evEl.textContent = `${t} - ${ev.title}`;
    } else {
      evEl.textContent = "No upcoming events";
    }

    const careEl = document.getElementById("wall-care");
    careEl.innerHTML = "";
    if (!data.care_due?.length) {
      careEl.textContent = "Care checks on track";
    } else {
      for (const c of data.care_due) {
        const div = document.createElement("div");
        div.className = "wall-care-item";
        div.textContent = c.message;
        careEl.appendChild(div);
      }
    }

    const focusEl = document.getElementById("wall-focus");
    if (data.focus) {
      focusEl.textContent = `${data.focus.subject}: ${data.focus.elapsed_min} / ${data.focus.budget_min} min`;
    } else {
      focusEl.textContent = "No focus session";
    }

    const wEl = document.getElementById("wall-weather");
    if (data.weather) {
      wEl.textContent = `${data.weather.temp_f}°F ${data.weather.summary} (feels ${data.weather.feels_f}°F)`;
    } else {
      wEl.textContent = "";
    }

    const alerts = document.getElementById("wall-alerts");
    if (alerts) alerts.textContent = `${data.alert_count || 0} alerts`;
  } catch (e) {
    console.error(e);
  }
}

async function tapCare(type) {
  await fetch("/api/care", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ type, source: "wall" }),
  });
  refreshWall();
}

document.addEventListener("DOMContentLoaded", () => {
  formatClock();
  setInterval(formatClock, 1000);
  refreshWall();
  setInterval(refreshWall, 30000);
  for (const [id, type] of [
    ["wall-water", "water"],
    ["wall-food", "food"],
    ["wall-bathroom", "bathroom"],
    ["wall-break", "break"],
  ]) {
    document.getElementById(id)?.addEventListener("click", () => tapCare(type));
  }
});