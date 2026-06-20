/* app.js — MelodyVerse AI shared client behavior */

// ── Build the animated waveform signature on the home page ─────────────────
function buildWaveform() {
  const el = document.querySelector(".waveform");
  if (!el) return;
  const bars = 36;
  el.innerHTML = "";
  for (let i = 0; i < bars; i++) {
    const bar = document.createElement("div");
    bar.className = "waveform__bar";
    const h = 20 + Math.round(Math.sin(i * 0.45) * 40 + 60 + Math.random() * 20);
    bar.style.height = `${Math.max(14, h)}px`;
    bar.style.animationDelay = `${(i % 12) * 0.07}s`;
    el.appendChild(bar);
  }
}

// ── Build mini bar sparkline on song-library cards ─────────────────────────
function buildSongBars() {
  document.querySelectorAll(".song-card__bars").forEach((el) => {
    el.innerHTML = "";
    const n = 22;
    for (let i = 0; i < n; i++) {
      const span = document.createElement("span");
      const h = 6 + Math.round(Math.abs(Math.sin(i * 0.6 + el.dataset.seed || 0)) * 28);
      span.style.height = `${h}px`;
      el.appendChild(span);
    }
  });
}

// ── Generic POST helper ─────────────────────────────────────────────────────
async function postJSON(url, body) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  return res.json();
}

// ── Training page wiring ───────────────────────────────────────────────────
function initTrainingPage() {
  const epochsSlider = document.getElementById("epochsSlider");
  const batchSlider = document.getElementById("batchSlider");
  const startBtn = document.getElementById("startTrainingBtn");
  const progressFill = document.getElementById("trainProgressFill");
  const progressLabel = document.getElementById("trainProgressLabel");
  const consoleEl = document.getElementById("trainConsole");
  const statusPill = document.getElementById("trainStatusPill");

  if (!startBtn) return; // not on this page

  epochsSlider.addEventListener("input", () => {
    document.getElementById("epochsValue").textContent = epochsSlider.value;
  });
  batchSlider.addEventListener("input", () => {
    document.getElementById("batchValue").textContent = batchSlider.value;
  });

  let poller = null;

  function renderLog(lines) {
    consoleEl.innerHTML = lines
      .map((l) => `<div class="console__line">${escapeHtml(l)}</div>`)
      .join("");
    consoleEl.scrollTop = consoleEl.scrollHeight;
  }

  function poll() {
    fetch("/api/training_status")
      .then((r) => r.json())
      .then((s) => {
        progressFill.style.width = `${s.progress || 0}%`;
        progressLabel.textContent = s.total
          ? `Epoch ${s.epoch}/${s.total} — ${s.progress || 0}%`
          : "Waiting…";
        if (s.log && s.log.length) renderLog(s.log);

        if (s.running) {
          statusPill.textContent = "Training";
          statusPill.className = "pill pill--pending";
          startBtn.disabled = true;
        } else if (s.error) {
          statusPill.textContent = "Error";
          statusPill.className = "pill pill--off";
          startBtn.disabled = false;
          clearInterval(poller);
        } else if (s.done) {
          statusPill.textContent = "Complete";
          statusPill.className = "pill pill--ok";
          startBtn.disabled = false;
          clearInterval(poller);
        }
      })
      .catch(() => {});
  }

  startBtn.addEventListener("click", async () => {
    startBtn.disabled = true;
    statusPill.textContent = "Starting…";
    statusPill.className = "pill pill--pending";
    const payload = {
      epochs: parseInt(epochsSlider.value, 10),
      batch_size: parseInt(batchSlider.value, 10),
    };
    const result = await postJSON("/api/start_training", payload);
    if (!result.success) {
      statusPill.textContent = "Error";
      statusPill.className = "pill pill--off";
      renderLog([result.error || "Could not start training."]);
      startBtn.disabled = false;
      return;
    }
    poller = setInterval(poll, 1500);
    poll();
  });

  // resume polling on load if a job is already running
  poll();
}

// ── Generator page wiring ──────────────────────────────────────────────────
function initGeneratorPage() {
  const startBtn = document.getElementById("startGenBtn");
  if (!startBtn) return;
  const statusPill = document.getElementById("genStatusPill");
  const consoleEl = document.getElementById("genConsole");
  const downloadLink = document.getElementById("genDownloadLink");

  let poller = null;

  function renderLog(lines) {
    consoleEl.innerHTML = lines
      .map((l) => `<div class="console__line">${escapeHtml(l)}</div>`)
      .join("");
    consoleEl.scrollTop = consoleEl.scrollHeight;
  }

  function poll() {
    fetch("/api/generation_status")
      .then((r) => r.json())
      .then((s) => {
        if (s.log && s.log.length) renderLog(s.log);
        if (s.running) {
          statusPill.textContent = "Composing";
          statusPill.className = "pill pill--pending";
          startBtn.disabled = true;
        } else if (s.error) {
          statusPill.textContent = "Error";
          statusPill.className = "pill pill--off";
          startBtn.disabled = false;
          clearInterval(poller);
        } else if (s.done) {
          statusPill.textContent = "Ready";
          statusPill.className = "pill pill--ok";
          startBtn.disabled = false;
          if (downloadLink) downloadLink.classList.remove("is-hidden");
          clearInterval(poller);
        }
      })
      .catch(() => {});
  }

  startBtn.addEventListener("click", async () => {
    startBtn.disabled = true;
    statusPill.textContent = "Starting…";
    statusPill.className = "pill pill--pending";
    const result = await postJSON("/api/start_generation", {});
    if (!result.success) {
      statusPill.textContent = "Error";
      statusPill.className = "pill pill--off";
      renderLog([result.error || "Could not start generation."]);
      startBtn.disabled = false;
      return;
    }
    poller = setInterval(poll, 1500);
    poll();
  });

  poll();
}

// ── Dataset page wiring — create songs / extract notes buttons ─────────────
function initDatasetPage() {
  const createBtn = document.getElementById("createSongsBtn");
  const extractBtn = document.getElementById("extractNotesBtn");
  const out = document.getElementById("pipelineOutput");

  function show(lines, ok) {
    if (!out) return;
    out.classList.remove("is-hidden");
    out.innerHTML = lines
      .map((l) => `<div class="console__line">${escapeHtml(l)}</div>`)
      .join("");
  }

  if (createBtn) {
    createBtn.addEventListener("click", async () => {
      createBtn.disabled = true;
      createBtn.textContent = "Generating…";
      const result = await postJSON("/api/create_songs", {});
      show((result.stdout || result.error || "").split("\n").filter(Boolean));
      createBtn.disabled = false;
      createBtn.textContent = "Generate 10 songs";
      if (result.success) setTimeout(() => location.reload(), 900);
    });
  }

  if (extractBtn) {
    extractBtn.addEventListener("click", async () => {
      extractBtn.disabled = true;
      extractBtn.textContent = "Extracting…";
      const result = await postJSON("/api/extract_notes", {});
      show((result.stdout || result.error || "").split("\n").filter(Boolean));
      extractBtn.disabled = false;
      extractBtn.textContent = "Extract notes";
      if (result.success) setTimeout(() => location.reload(), 900);
    });
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

document.addEventListener("DOMContentLoaded", () => {
  buildWaveform();
  buildSongBars();
  initTrainingPage();
  initGeneratorPage();
  initDatasetPage();
});
