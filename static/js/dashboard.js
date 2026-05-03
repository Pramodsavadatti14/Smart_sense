document.addEventListener("DOMContentLoaded", () => {

  // ================= BASIC STATE =================
  let selectedDevice = null;
  let lastUpdateTs = 0;
  let pollTimer = null;

  let FALL_FREEZE = false;
  let FALL_TIMER = null;

  // 🔴 DISCONNECT WATCHDOG
  let lastDataTime = 0;
  const DISCONNECT_THRESHOLD = 2500; // ms

  // ================= SOCKET (OPTIONAL) =================
  const socket = io({ transports: ["websocket"] });

  // ================= DOM ELEMENTS =================
  const userSelect   = document.getElementById("userSelect");
  const personName   = document.getElementById("personName");
  const personImage  = document.getElementById("personImage");
  const deviceStatus = document.getElementById("deviceStatus");

  const rollEl  = document.getElementById("roll");
  const pitchEl = document.getElementById("pitch");
  const yawEl   = document.getElementById("yaw");
  const accEl   = document.getElementById("acc");
  const actEl   = document.getElementById("activityLabel");
  const histEl  = document.getElementById("eventHistory");
  const warningBox = document.getElementById("warningBox");

  // ================= AUDIO (ROBUST & SILENT) =================
  let AUDIO_UNLOCKED = false;
  let audioCtx = null;

  const fallAudio = new Audio("/static/sounds/fall_alert.mp3");
  fallAudio.loop = true;
  fallAudio.preload = "auto";

  const enableBtn = document.getElementById("enableSoundBtn");

  if (enableBtn) {
    enableBtn.addEventListener("click", async () => {
      try {
        if (!audioCtx) {
          audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        }

        if (audioCtx.state !== "running") {
          await audioCtx.resume();
        }

        fallAudio.muted = true;
        await fallAudio.play();
        fallAudio.pause();
        fallAudio.currentTime = 0;
        fallAudio.muted = false;

        AUDIO_UNLOCKED = true;
        console.log("✅ Audio unlocked");

      } catch (e) {
        console.warn("Audio unlock blocked (safe to ignore)");
      }

      enableBtn.innerText = "🔊 Alerts Enabled";
      enableBtn.classList.remove("btn-outline-light");
      enableBtn.classList.add("btn-success");
      enableBtn.disabled = true;
    });
  }

  // ================= LOAD USERS =================
  async function loadUsers() {
    try {
      const res = await fetch("/persons");
      const users = await res.json();

      userSelect.innerHTML = `<option value="">-- Select User --</option>`;

      users.forEach(u => {
        const opt = document.createElement("option");
        opt.value = u.device_ip;
        opt.textContent = u.name;
        opt.dataset.image = u.image || "";
        userSelect.appendChild(opt);
      });

      console.log("✅ Users loaded:", users);
    } catch (e) {
      console.error("❌ Failed to load users", e);
    }
  }

  loadUsers();

  // ================= USER SELECTION =================
  userSelect.addEventListener("change", () => {
    const opt = userSelect.selectedOptions[0];
    if (!opt || !opt.value) return;

    if (pollTimer) clearInterval(pollTimer);

    selectedDevice = opt.value;
    lastUpdateTs = 0;
    lastDataTime = 0;
    FALL_FREEZE = false;

    personName.innerText = opt.textContent;
    personImage.src = opt.dataset.image
      ? "/static/images/users/" + opt.dataset.image
      : "/static/images/users/default.png";

    deviceStatus.innerText = "CONNECTING...";
    deviceStatus.className = "badge bg-warning";

    socket.emit("subscribe", { device_ip: selectedDevice });

    // 🔥 FAST POLLING (200 ms)
    pollTimer = setInterval(fetchLatestFast, 200);
  });

  // ================= FAST FETCH =================
  async function fetchLatestFast() {
    if (!selectedDevice || FALL_FREEZE) return;

    try {
      const r = await fetch("/latest/" + encodeURIComponent(selectedDevice));
      const d = await r.json();
      if (!d.ok || !d.timestamp) return;

      const ts = new Date(d.timestamp).getTime();
      if (ts <= lastUpdateTs) return;

      lastUpdateTs = ts;
      lastDataTime = Date.now();   // 🔴 heartbeat update

      deviceStatus.innerText = "CONNECTED";
      deviceStatus.className = "badge bg-success";

      updateUI(d);

    } catch (e) {
      console.warn("fetchLatestFast error", e);
    }
  }

  // ================= DISCONNECT WATCHDOG =================
  setInterval(() => {
    if (!selectedDevice) return;
    if (FALL_FREEZE) return;
    if (!lastDataTime) return;

    const diff = Date.now() - lastDataTime;

    if (diff > DISCONNECT_THRESHOLD) {
      deviceStatus.innerText = "DISCONNECTED";
      deviceStatus.className = "badge bg-danger";
    }
  }, 500);

  // ================= UI UPDATE =================
  function updateUI(d) {

    // ---------- FALL ----------
    if (d.fall === 1 && !FALL_FREEZE) {
      FALL_FREEZE = true;

      if (AUDIO_UNLOCKED) {
        fallAudio.currentTime = 0;
        fallAudio.play().catch(() => {});
      }

      warningBox.className = "alert alert-danger";
      warningBox.innerHTML = "🚨 <b>FALL DETECTED!</b> Immediate attention required.";
      warningBox.classList.remove("d-none");

      actEl.innerText = "🚨 FALL";

      if (FALL_TIMER) clearTimeout(FALL_TIMER);

      FALL_TIMER = setTimeout(() => {
        fallAudio.pause();
        fallAudio.currentTime = 0;
        FALL_FREEZE = false;
        warningBox.classList.add("d-none");
      }, 7000);

      return;
    }

    // ---------- SLEEP / DOZY ----------
    if (d.sleep === 1) {
      warningBox.className = "alert alert-warning";
      warningBox.innerHTML = "😴 <b>Person appears drowsy (Dozy)</b>";
      warningBox.classList.remove("d-none");
      actEl.innerText = "😴 SLEEP";
    } else {
      warningBox.classList.add("d-none");
      actEl.innerText = d.label;
    }

    // ---------- SENSOR VALUES ----------
    rollEl.innerText  = fmt(d.roll);
    pitchEl.innerText = fmt(d.pitch);
    yawEl.innerText   = fmt(d.yaw);
    accEl.innerText   = `${fmt(d.accX)}, ${fmt(d.accY)}, ${fmt(d.accZ)}`;

    // ---------- EVENT HISTORY ----------
    const row = document.createElement("div");
    row.textContent = `${actEl.innerText} @ ${new Date(d.timestamp).toLocaleTimeString()}`;
    histEl.prepend(row);

    if (histEl.children.length > 20) {
      histEl.removeChild(histEl.lastChild);
    }
  }

  function fmt(v) {
    return (v !== null && v !== undefined) ? Number(v).toFixed(2) : "--";
  }

});
