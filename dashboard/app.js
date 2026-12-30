// Vada Pav Machine — Web Bluetooth dashboard (ordering + PIN-locked machine settings)
// UUIDs must match the ESP32 firmware.
const SERVICE = "6e7a0001-5a1e-4c2b-9b7d-7661646170a1";
const CMD     = "6e7a0002-5a1e-4c2b-9b7d-7661646170a1";   // write
const STATUS  = "6e7a0003-5a1e-4c2b-9b7d-7661646170a1";   // read + notify
const CONFIG  = "6e7a0004-5a1e-4c2b-9b7d-7661646170a1";   // read + notify (settings)
const DEG = 2.5;                                          // degrees per encoder edge

const $ = (id) => document.getElementById(id);
const views = ["vUnsupported", "vConnect", "vHome", "vOrder", "vMaking", "vReady", "vBusy", "vError", "vPin", "vSettings"];
let device = null, cmdChar = null, statusChar = null, configChar = null;
let lastStatus = null, userLeft = false, adminMode = false, cfg = null;
let lastMi = null;   // last firmware message id shown
let uiLock = null;   // 'pin' or 'settings' while the owner screens are open - status updates must not switch views

function show(v) {
  views.forEach((x) => $(x).classList.toggle("hidden", x !== v));
  const connected = !!device && v !== "vConnect" && v !== "vUnsupported";
  $("btnDisconnect").classList.toggle("hidden", !connected);
  const owner = v === "vPin" || v === "vSettings" || v === "vHome";
  $("btnAdmin").classList.toggle("hidden", !connected || owner);
  $("btnHomeCheck").classList.toggle("hidden", !connected || owner || v !== "vOrder");
}
function toast(msg) { const t = $("toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2600); }
function setLink(on, text) { $("link").classList.toggle("on", on); $("link").classList.toggle("off", !on); $("linkText").textContent = text; }
function buzz(p) { if (navigator.vibrate) navigator.vibrate(p); }

// ------------------------------------------------------------------ connect
async function connect() {
  try {
    $("btnConnect").disabled = true; $("btnConnect").textContent = "Searching…";
    device = await navigator.bluetooth.requestDevice({ filters: [{ services: [SERVICE] }, { namePrefix: "VadaPav" }], optionalServices: [SERVICE] });
    device.addEventListener("gattserverdisconnected", onDisconnected);
    userLeft = false;
    await attach();
  } catch (e) {
    if (e.name !== "NotFoundError") toast("Could not connect: " + e.message);
    device = null; show("vConnect");
  } finally { $("btnConnect").disabled = false; $("btnConnect").textContent = "Connect to the machine"; }
}
async function attach() {
  setLink(false, "Connecting…");
  const server = await device.gatt.connect();
  const svc = await server.getPrimaryService(SERVICE);
  cmdChar = await svc.getCharacteristic(CMD);
  statusChar = await svc.getCharacteristic(STATUS);
  await statusChar.startNotifications();
  statusChar.addEventListener("characteristicvaluechanged", refresh);
  try {                                                    // settings channel (newer firmware)
    configChar = await svc.getCharacteristic(CONFIG);
    await configChar.startNotifications();
    configChar.addEventListener("characteristicvaluechanged", readConfig);
  } catch (_) { configChar = null; }
  setLink(true, "Connected");
  toast("Connected to " + (device.name || "the machine"));
  adminMode = false; lastMi = null;
  uiLock = "home"; show("vHome");            // home check every time we connect
  await refresh();
  readConfig();
}
async function onDisconnected() {
  setLink(false, "Not connected"); cmdChar = statusChar = configChar = null; adminMode = false; uiLock = null;
  if (userLeft || !device) { show("vConnect"); return; }
  toast("Connection lost - reconnecting…");
  for (let i = 0; i < 5 && device && !userLeft; i++) {
    try { await new Promise((r) => setTimeout(r, 1200)); await attach(); return; } catch (_) {}
  }
  device = null; show("vConnect");
}
function disconnect() { userLeft = true; if (device && device.gatt.connected) device.gatt.disconnect(); device = null; adminMode = false; uiLock = null; show("vConnect"); }

// ------------------------------------------------------------------ status
async function refresh() {
  if (!statusChar) return;
  try {
    const v = await statusChar.readValue();                // full value even if a notification was cut by the MTU
    render(JSON.parse(new TextDecoder().decode(v)));
  } catch (_) { /* next notification will fix it */ }
}
const STATE_NAME = ["Ready", "Making", "Pick up", "Error", "Busy"];
function render(s) {
  const prev = lastStatus; lastStatus = s;
  if (s.mi !== undefined) {                              // show machine replies as pop-ups
    if (lastMi !== null && s.mi !== lastMi && s.m && uiLock) toast(s.m);
    lastMi = s.mi;
  }
  if (uiLock === "home" && (s.s === 1 || s.s === 2)) uiLock = null;   // an order is running: skip home check
  $("served").textContent = s.n ? `${s.n} vada pav served by this machine` : "";
  if (uiLock) { renderLive(s); return; }                 // owner screens stay open
  if (s.s === 0) {
    if (prev && (prev.s === 1 || prev.s === 2)) toast("Enjoy! 😋");
    show("vOrder");
  } else if (s.s === 1) {
    show("vMaking"); $("barFill").style.width = Math.max(4, s.p) + "%"; $("stepText").textContent = s.t; drawSteps(s);
  } else if (s.s === 2) {
    if (!prev || prev.s !== 2) buzz([200, 100, 200, 100, 400]);
    show("vReady");
  } else if (s.s === 3) {
    $("errText").textContent = s.e || "The machine stopped."; show("vError");
  } else {
    $("busyTitle").textContent = "Getting ready…"; $("busyText").textContent = s.t || "One moment."; show("vBusy");
  }
}
function drawSteps(s) {
  const w = (s.w || "111").split("").map((c) => c === "1");   // sweet, hot, top
  const list = ["Bottom pav"];
  if (w[1]) list.push("Spicy chutney");
  if (w[0]) list.push("Sweet chutney");
  list.push("Vada");
  if (w[2]) list.push("Top pav");
  list.push("Serving");
  const idx = Math.min(list.length - 1, Math.max(0, Math.floor(((s.p - 8) / 87) * list.length)));
  $("steps").innerHTML = list.map((x, i) => `<li class="${i < idx ? "done" : i === idx ? "now" : ""}">${x}</li>`).join("");
}

// ------------------------------------------------------------------ commands (queued, one at a time)
let sendChain = Promise.resolve();
function send(text) {
  sendChain = sendChain.then(async () => {
    if (!cmdChar) { toast("Not connected"); return; }
    try {
      const data = new TextEncoder().encode(text);
      if (cmdChar.writeValueWithResponse) await cmdChar.writeValueWithResponse(data);
      else await cmdChar.writeValue(data);
    } catch (e) { toast("Send failed: " + e.message); }
  });
  return sendChain.then(() => setTimeout(refresh, 250));
}
function order() {
  buzz(40);
  send(`O,${+$("optSweet").checked},${+$("optHot").checked},${+$("optTop").checked}`);
}

// ------------------------------------------------------------------ admin / settings
// [settings key, station name for GOST/TEACH, label]
const STATIONS = [
  ["homep", "home", "🏠 Home / rest position"],
  ["pav", "pav", "Pav dropper"], ["vada", "vada", "Vada dropper"], ["hot", "hot", "Spicy chutney"],
  ["sweet", "sweet", "Sweet chutney"], ["deliver", "deliver", "Delivery / gate"],
];
// key, label, unit, min, max, step, group
const PARAMS = [
  ["stop",    "Stop time at each station", "ms", 0, 60000, 100, "Order timing"],
  ["drop",    "Dropper hold at drop angle", "ms", 100, 10000, 50, "Order timing"],
  ["sweetms", "Sweet chutney pump time", "ms", 0, 20000, 100, "Order timing"],
  ["hotms",   "Spicy chutney pump time", "ms", 0, 20000, 100, "Order timing"],
  ["gatems",  "Gate move time", "ms", 0, 5000, 50, "Order timing"],
  ["pickup",  "Auto-ready after serving (0 = wait for customer)", "s", 0, 600, 1, "Order timing"],

  ["pavL",  "Pav servo — load angle", "°", 0, 180, 1, "Servo angles"],
  ["pavD",  "Pav servo — drop angle", "°", 0, 180, 1, "Servo angles"],
  ["vadaL", "Vada servo — load angle", "°", 0, 180, 1, "Servo angles"],
  ["vadaD", "Vada servo — drop angle", "°", 0, 180, 1, "Servo angles"],
  ["gateC", "Gate — closed angle", "°", 0, 180, 1, "Servo angles"],
  ["gateO", "Gate — open angle", "°", 0, 180, 1, "Servo angles"],

  ["duty",   "Turntable speed (PWM duty)", "0-255", 30, 255, 1, "Turntable"],
  ["kick",   "Start kick power", "0-255", 0, 255, 1, "Turntable"],
  ["kickms", "Start kick time", "ms", 0, 1000, 10, "Turntable"],
  ["lead",   "Stop early by (edges, 1 = 2.5°)", "edges", 0, 10, 1, "Turntable"],
  ["brake",  "Brake time", "ms", 0, 1000, 10, "Turntable"],
  ["freq",   "Motor PWM frequency", "Hz", 50, 20000, 50, "Turntable"],
  ["mrev",   "Reverse motor direction (0 / 1)", "", 0, 1, 1, "Turntable"],

  ["deb",  "Encoder debounce", "µs", 200, 20000, 100, "Encoder"],
  ["hgap", "HOME gap ratio ×10 (22 = 2.2×)", "", 15, 40, 1, "Encoder"],
  ["hwin", "HOME re-sync window", "edges", 1, 20, 1, "Encoder"],

  ["bright", "Light brightness", "0-255", 0, 255, 5, "Light & relays"],
  ["rlow",   "Relay active-LOW (1) / active-HIGH (0)", "", 0, 1, 1, "Light & relays"],
];

function openAdmin() {
  uiLock = "pin"; $("pinInput").value = ""; show("vPin"); setTimeout(() => $("pinInput").focus(), 100);
}
async function unlock() {
  const pin = $("pinInput").value.trim();
  if (!pin) return;
  await send("AUTH," + pin);
  await new Promise((r) => setTimeout(r, 400));
  await refresh();
  if (lastStatus && lastStatus.au === 1) {
    adminMode = true; uiLock = "settings";
    buildSettings();
    $("cfgWarn").classList.toggle("hidden", !!configChar);
    show("vSettings");
    await send("GET");
    setTimeout(readConfig, 400);
    renderLive(lastStatus);
  } else if (!lastStatus || lastStatus.au === undefined) toast("This machine has old firmware - flash VadaPavMachine_FINAL");
  else toast("Wrong PIN");
}
function closeAdmin() { adminMode = false; uiLock = null; render(lastStatus || { s: 0 }); }

async function readConfig() {
  if (!configChar) return;
  try {
    const v = await configChar.readValue();
    const txt = new TextDecoder().decode(v);
    if (!txt.startsWith("{")) return;
    cfg = JSON.parse(txt);
    fillSettings();
  } catch (_) {}
}

function buildSettings() {
  // stations
  $("stations").innerHTML = STATIONS.map(([k, name, label]) => `
    <div class="strow">
      <div class="stname"><b>${label}</b><small id="st_${k}_now">–</small></div>
      <input class="field small" type="number" step="2.5" min="0" max="357.5" id="st_${k}">
      <button class="chip" data-cmd="GOST,${name}">Go</button>
      <button class="chip ok" data-cmd="TEACH,${name}">Set here</button>
    </div>`).join("");
  // params by group
  let html = "", group = "";
  PARAMS.forEach(([k, label, unit, mn, mx, step, g]) => {
    if (g !== group) { html += `${group ? "</div>" : ""}<h4>${g}</h4><div class="pgroup">`; group = g; }
    html += `<label class="prow"><span>${label}</span><span class="pin"><input class="field small" type="number" id="p_${k}" min="${mn}" max="${mx}" step="${step}"><em>${unit}</em></span></label>`;
  });
  $("params").innerHTML = html + "</div>";
  document.querySelectorAll("#vSettings [data-cmd], #vHome [data-cmd]").forEach((b) => b.onclick = () => runCmd(b.dataset.cmd, b));
}
function fillSettings() {
  if (!cfg) return;
  STATIONS.forEach(([k]) => {
    if (cfg[k] === undefined) return;
    $("st_" + k).value = (cfg[k] * DEG).toFixed(1);
    $("st_" + k + "_now").textContent = `saved: ${(cfg[k] * DEG).toFixed(1)}°`;
  });
  PARAMS.forEach(([k]) => { if (cfg[k] !== undefined) $("p_" + k).value = cfg[k]; });
}
function renderLive(s) {
  if (!s) return;
  const st = s.b ? "Moving…" : (STATE_NAME[s.s] || "–");
  $("hvPos").textContent = s.h ? `${(s.a * DEG).toFixed(1)}°` : "not homed";
  $("hvState").textContent = st;
  if (cfg && cfg.homep !== undefined) $("hvHome").textContent = `${(cfg.homep * DEG).toFixed(1)}°`;
  $("lvPos").textContent = s.h ? `${(s.a * DEG).toFixed(1)}°` : "not homed";
  $("lvState").textContent = s.b ? "Moving…" : (STATE_NAME[s.s] || "–") + (s.s === 3 && s.e ? ` (${s.e})` : "");
  $("lvGate").textContent = s.g ? "Open" : "Closed";
}
function pressed(btn) { if (!btn) return; btn.classList.add("sent"); setTimeout(() => btn.classList.remove("sent"), 600); }
async function runCmd(c, btn) {
  pressed(btn);
  if (c === "TEST" && !confirm("Run a full test order now?")) return;
  if (c.startsWith("TEACH") && !(lastStatus && lastStatus.h)) { toast("Press Home first"); return; }
  await send(c);
  if (c.startsWith("TEACH")) setTimeout(readConfig, 500);
}
async function applyAll() {
  if (!cfg) { toast("Settings not loaded yet - press Reload"); return; }
  const changes = [];
  STATIONS.forEach(([k]) => {
    const deg = parseFloat($("st_" + k).value);
    if (!isNaN(deg)) { const e = ((Math.round(deg / DEG) % 144) + 144) % 144; if (e !== cfg[k]) changes.push([k, e]); }
  });
  PARAMS.forEach(([k]) => {
    const v = parseInt($("p_" + k).value, 10);
    if (!isNaN(v) && v !== cfg[k]) changes.push([k, v]);
  });
  if (!changes.length) { toast("Nothing changed"); return; }
  $("btnApply").disabled = true;
  for (const [k, v] of changes) await send(`SET,${k},${v}`);
  await send("SAVE");
  $("btnApply").disabled = false;
  toast(`Saved ${changes.length} setting${changes.length > 1 ? "s" : ""}`);
  setTimeout(readConfig, 400);
}

// ------------------------------------------------------------------ start
$("btnConnect").onclick = connect;
$("btnOrder").onclick = order;
$("btnStop").onclick = () => { if (confirm("Cancel this order?")) send("S"); };
$("btnPicked").onclick = () => send("P");
$("btnClear").onclick = () => send("C");
$("btnDisconnect").onclick = disconnect;
$("btnAdmin").onclick = openAdmin;
$("btnPin").onclick = unlock;
$("pinInput").addEventListener("keydown", (e) => { if (e.key === "Enter") unlock(); });
$("btnPinBack").onclick = closeAdmin;
$("btnSetBack").onclick = closeAdmin;
$("btnGo").onclick = () => { const d = parseFloat($("goDeg").value); if (!isNaN(d)) send("GO," + d); };
$("btnApply").onclick = applyAll;
$("btnHomeOk").onclick = () => { uiLock = null; render(lastStatus || { s: 0 }); };
$("btnHomeCheck").onclick = () => { uiLock = "home"; show("vHome"); renderLive(lastStatus); readConfig(); };
$("btnReload").onclick = async () => { await send("GET"); setTimeout(readConfig, 400); };
$("btnDefaults").onclick = async () => { if (confirm("Restore ALL settings to factory defaults?")) { await send("DEFAULTS"); setTimeout(readConfig, 500); } };
document.querySelectorAll("#vSettings [data-cmd], #vHome [data-cmd]").forEach((b) => b.onclick = () => runCmd(b.dataset.cmd, b));
setInterval(() => { if (statusChar && device && device.gatt.connected) refresh(); }, 1500);   // safety poll

if (!("bluetooth" in navigator)) show("vUnsupported");
else show("vConnect");
