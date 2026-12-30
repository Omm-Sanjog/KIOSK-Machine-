// Vada Pav Machine - Web Bluetooth ordering dashboard
// Must match the UUIDs in the ESP32 firmware.
const SERVICE = "6e7a0001-5a1e-4c2b-9b7d-7661646170a1";
const CMD     = "6e7a0002-5a1e-4c2b-9b7d-7661646170a1";   // write
const STATUS  = "6e7a0003-5a1e-4c2b-9b7d-7661646170a1";   // read + notify

const $ = (id) => document.getElementById(id);
const views = ["vUnsupported", "vConnect", "vOrder", "vMaking", "vReady", "vBusy", "vError"];
let device = null, cmdChar = null, statusChar = null, lastStatus = null, myOrder = null, userLeft = false;

function show(v) { views.forEach((x) => $(x).classList.toggle("hidden", x !== v)); $("btnDisconnect").classList.toggle("hidden", !device || v === "vConnect" || v === "vUnsupported"); }
function toast(msg) { const t = $("toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2600); }
function setLink(on, text) { $("link").classList.toggle("on", on); $("link").classList.toggle("off", !on); $("linkText").textContent = text; }
function buzz(p) { if (navigator.vibrate) navigator.vibrate(p); }

// ---------------------------------------------------------------- connect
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
  setLink(true, "Connected");
  toast("Connected to " + (device.name || "the machine"));
  await refresh();
}
async function onDisconnected() {
  setLink(false, "Not connected"); cmdChar = statusChar = null;
  if (userLeft || !device) { show("vConnect"); return; }
  toast("Connection lost - reconnecting…");
  for (let i = 0; i < 5 && device && !userLeft; i++) {
    try { await new Promise((r) => setTimeout(r, 1200)); await attach(); return; } catch (_) {}
  }
  device = null; show("vConnect");
}
function disconnect() { userLeft = true; if (device && device.gatt.connected) device.gatt.disconnect(); device = null; show("vConnect"); }

// ---------------------------------------------------------------- status
async function refresh() {
  if (!statusChar) return;
  try {
    const v = await statusChar.readValue();              // full value, even if the notification was cut by the MTU
    const s = JSON.parse(new TextDecoder().decode(v));
    render(s);
  } catch (_) { /* next notification will fix it */ }
}
function render(s) {
  const prev = lastStatus; lastStatus = s;
  $("served").textContent = s.n ? `${s.n} vada pav served by this machine` : "";
  if (s.s === 0) {                                         // ready
    if (prev && (prev.s === 1 || prev.s === 2)) { toast("Enjoy! 😋"); myOrder = null; }
    show("vOrder");
  } else if (s.s === 1) {                                  // making
    show("vMaking"); $("barFill").style.width = Math.max(4, s.p) + "%"; $("stepText").textContent = s.t; drawSteps(s);
  } else if (s.s === 2) {                                  // pick up
    if (!prev || prev.s !== 2) buzz([200, 100, 200, 100, 400]);
    show("vReady");
  } else if (s.s === 3) {                                  // error
    $("errText").textContent = s.e || "The machine stopped."; show("vError");
  } else {                                                 // starting / homing
    $("busyTitle").textContent = "Getting ready…"; $("busyText").textContent = s.t || "One moment."; show("vBusy");
  }
}
function drawSteps(s) {
  const w = (s.w || "111").split("").map((c) => c === "1");
  const list = [["Bottom pav", /PAV/], ["Vada", /VADA/]];
  if (w[0]) list.push(["Sweet chutney", /SWEET/]);
  if (w[1]) list.push(["Spicy chutney", /HOT/]);
  if (w[2]) list.push(["Top pav", /PAV/]);
  list.push(["Serving at the gate", /DELIVER|door/i]);
  // which item is active: walk the list in order using progress
  const idx = Math.min(list.length - 1, Math.floor((s.p / 100) * list.length));
  $("steps").innerHTML = list.map((x, i) => `<li class="${i < idx ? "done" : i === idx ? "now" : ""}">${x[0]}</li>`).join("");
}

// ---------------------------------------------------------------- commands
async function send(text) {
  if (!cmdChar) { toast("Not connected"); return; }
  try { await cmdChar.writeValue(new TextEncoder().encode(text)); setTimeout(refresh, 250); }
  catch (e) { toast("Send failed: " + e.message); }
}
function order() {
  myOrder = { sweet: $("optSweet").checked, hot: $("optHot").checked, top: $("optTop").checked };
  buzz(40);
  send(`O,${+myOrder.sweet},${+myOrder.hot},${+myOrder.top}`);
}

// ---------------------------------------------------------------- start
$("btnConnect").onclick = connect;
$("btnOrder").onclick = order;
$("btnStop").onclick = () => { if (confirm("Cancel this order?")) send("S"); };
$("btnPicked").onclick = () => send("P");
$("btnClear").onclick = () => send("C");
$("btnDisconnect").onclick = disconnect;
setInterval(() => { if (statusChar && device && device.gatt.connected) refresh(); }, 2000);   // safety poll

if (!("bluetooth" in navigator)) show("vUnsupported");
else show("vConnect");
