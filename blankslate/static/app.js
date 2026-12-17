const $ = (id) => document.getElementById(id);
let latest = null;

function drawWorld(position, size, geometry = []) {
  const canvas = $("world-canvas");
  const rect = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, Math.floor(rect.width * ratio));
  canvas.height = Math.max(1, Math.floor(rect.height * ratio));
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  const w = rect.width, h = rect.height;
  ctx.fillStyle = "#111713";
  ctx.fillRect(0, 0, w, h);
  const mapSize = Math.min(w, h);
  const offsetX = (w - mapSize) / 2;
  const sx = (x) => offsetX + (x / size) * mapSize;
  const sy = (y) => h - (y / size) * mapSize;
  ctx.save();
  ctx.beginPath();
  ctx.rect(offsetX, 0, mapSize, mapSize);
  ctx.clip();
  ctx.strokeStyle = "#253229";
  ctx.lineWidth = 1;
  for (let i = 1; i < 10; i++) {
    const x = offsetX + (mapSize / 10) * i, y = (mapSize / 10) * i;
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, mapSize); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(offsetX, y); ctx.lineTo(offsetX + mapSize, y); ctx.stroke();
  }
  ctx.restore();
  ctx.strokeStyle = "#526253";
  ctx.strokeRect(offsetX + .5, .5, mapSize - 1, mapSize - 1);
  geometry.forEach((item) => {
    ctx.strokeStyle = item.color || "#a9b5ab";
    ctx.fillStyle = item.color || "#a9b5ab";
    ctx.lineWidth = 1.5;
    if (item.kind === "point") {
      ctx.beginPath(); ctx.arc(sx(item.x), sy(item.y), 2.5, 0, Math.PI * 2); ctx.fill();
    } else if (item.kind === "circle") {
      ctx.beginPath(); ctx.ellipse(sx(item.x), sy(item.y), Math.max(1, (item.radius_m / size) * mapSize), Math.max(1, (item.radius_m / size) * mapSize), 0, 0, Math.PI * 2); ctx.stroke();
    } else if (item.kind === "line" || item.kind === "polygon") {
      ctx.beginPath();
      item.points.forEach((p, i) => i ? ctx.lineTo(sx(p[0]), sy(p[1])) : ctx.moveTo(sx(p[0]), sy(p[1])));
      if (item.kind === "polygon") ctx.closePath();
      ctx.stroke();
    }
  });
  const px = sx(position.x);
  const py = sy(position.y);
  ctx.strokeStyle = "#c7f36b";
  ctx.beginPath(); ctx.arc(px, py, 5, 0, Math.PI * 2); ctx.stroke();
  ctx.fillStyle = "#c7f36b";
  ctx.beginPath(); ctx.arc(px, py, 1.8, 0, Math.PI * 2); ctx.fill();
}

function renderEvents(events) {
  $("activity-count").textContent = events.length + " EVENTS";
  const root = $("events");
  if (!events.length) {
    root.innerHTML = '<div class="empty">No activity recorded. Start the experiment to observe its decisions.</div>';
    return;
  }
  root.innerHTML = events.slice().reverse().map((event) => {
    const time = new Date(event.created_at).toLocaleTimeString([], {hour: "2-digit", minute: "2-digit", second: "2-digit"});
    const detail = event.detail && Object.keys(event.detail).length ? JSON.stringify(event.detail) : "";
    return '<article class="event"><time>' + time + '</time><div><strong>' +
      escapeHtml(event.summary) + '</strong><small>' + escapeHtml(detail) +
      '</small></div></article>';
  }).join("");
}

function renderMemories(memories) {
  const root = $("memories");
  root.innerHTML = memories.length
    ? memories.slice().reverse().map(m => '<div class="memory-item">' + escapeHtml(m.content) + '</div>').join("")
    : '<p class="empty">No memories recorded.</p>';
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}

async function refresh() {
  try {
    const response = await fetch("/api/status", {cache: "no-store"});
    if (!response.ok) throw new Error("Observer unavailable");
    const data = await response.json();
    latest = data;
    $("connection-dot").parentElement.classList.add("online");
    $("connection-label").textContent = "CONNECTED";
    $("run-state").textContent = data.running ? "RUNNING" : "STOPPED";
    $("state-indicator").style.background = data.running ? "var(--accent)" : "#727c75";
    $("start-button").disabled = data.running;
    $("stop-button").disabled = !data.running;
    $("model").textContent = data.model;
    $("position").textContent = Math.round(data.position.x).toLocaleString() + " · " + Math.round(data.position.y).toLocaleString() + " m";
    $("world-coordinates").textContent = "X " + Math.round(data.position.x).toLocaleString() + " / Y " + Math.round(data.position.y).toLocaleString();
    $("event-count").textContent = data.event_count;
    $("memory-count").textContent = data.memory_count;
    $("docker-state").textContent = data.docker_available ? "DOCKER AVAILABLE" : "DOCKER UNAVAILABLE";
    $("last-error").hidden = !data.last_error;
    $("last-error").textContent = data.last_error || "";
    renderEvents(data.recent_events || []);
    renderMemories(data.memories || []);
    drawWorld(data.position, data.world_size_m, data.geometry || []);
  } catch (error) {
    $("connection-dot").parentElement.classList.remove("online");
    $("connection-label").textContent = "DISCONNECTED";
  }
}

async function post(path) {
  const response = await fetch(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: "{}"});
  if (!response.ok) throw new Error("Request failed");
  await refresh();
}
$("start-button").addEventListener("click", () => post("/api/start").catch(console.error));
$("stop-button").addEventListener("click", () => post("/api/stop").catch(console.error));
window.addEventListener("resize", () => latest && drawWorld(latest.position, latest.world_size_m, latest.geometry || []));
refresh();
setInterval(refresh, 2000);
