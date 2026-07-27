const ENTITY_COLORS = {
  EMAIL:   "#4C8DFF",
  URL:     "#3ED0C4",
  HASHTAG: "#9B7BFF",
  MENTION: "#5AC8FA",
  MONEY:   "#55C9A0",
  TIME:    "#E8C25A",
  DATE:    "#E88AC0",
  PHONE:   "#E8A15A",
};

const inputText = document.getElementById("input-text");
const analyzeBtn = document.getElementById("analyze-btn");
const statusText = document.getElementById("status-text");
const annotatedEl = document.getElementById("annotated-text");
const legendEl = document.getElementById("legend");
const statsGrid = document.getElementById("stats-grid");
const gaugeMarker = document.getElementById("gauge-marker");
const sentimentDetail = document.getElementById("sentiment-detail");
const freqBars = document.getElementById("freq-bars");
const properNounsEl = document.getElementById("proper-nouns");

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function renderAnnotated(rawText, entities) {
  if (!entities.length) {
    annotatedEl.innerHTML = `<span>${escapeHtml(rawText)}</span>`;
    legendEl.innerHTML = `<span class="legend-item">no patterns matched</span>`;
    return;
  }

  let html = "";
  let cursor = 0;
  for (const ent of entities) {
    html += escapeHtml(rawText.slice(cursor, ent.start));
    const color = ENTITY_COLORS[ent.label] || "#4C8DFF";
    html += `<mark class="entity-mark" data-label="${ent.label}" style="background:${color}22;color:${color};box-shadow:inset 0 0 0 1px ${color}55;">${escapeHtml(ent.text)}</mark>`;
    cursor = ent.end;
  }
  html += escapeHtml(rawText.slice(cursor));
  annotatedEl.innerHTML = html;

  const seenLabels = [...new Set(entities.map((e) => e.label))];
  legendEl.innerHTML = seenLabels
    .map((label) => {
      const color = ENTITY_COLORS[label] || "#4C8DFF";
      return `<span class="legend-item" style="border-color:${color}66;color:${color}">${label}</span>`;
    })
    .join("");
}

function renderStats(stats) {
  const items = [
    ["characters", "characters"],
    ["words", "words"],
    ["sentences", "sentences"],
    ["avg_words_per_sentence", "avg words / sentence"],
  ];
  statsGrid.innerHTML = items
    .map(
      ([key, label]) => `
      <div class="stat-box">
        <div class="stat-value">${stats[key]}</div>
        <div class="stat-label">${label}</div>
      </div>`
    )
    .join("");
}

function renderSentiment(sentiment) {
  // score ranges -1..1, map to 0%..100%
  const pct = ((sentiment.score + 1) / 2) * 100;
  gaugeMarker.style.left = `calc(${pct}% - 1.5px)`;
  sentimentDetail.textContent =
    `${sentiment.label} (score ${sentiment.score}) — ` +
    `${sentiment.positive_hits} positive cue${sentiment.positive_hits === 1 ? "" : "s"}, ` +
    `${sentiment.negative_hits} negative cue${sentiment.negative_hits === 1 ? "" : "s"} matched.`;
}

function renderFrequency(freq) {
  if (!freq.length) {
    freqBars.innerHTML = `<span class="chip-empty">no notable tokens</span>`;
    return;
  }
  const max = freq[0][1];
  freqBars.innerHTML = freq
    .map(
      ([word, count]) => `
      <div class="freq-row">
        <span class="freq-word">${escapeHtml(word)}</span>
        <div class="freq-track"><div class="freq-fill" style="width:${(count / max) * 100}%"></div></div>
        <span class="freq-count">${count}</span>
      </div>`
    )
    .join("");
}

function renderProperNouns(nouns) {
  if (!nouns.length) {
    properNounsEl.innerHTML = `<span class="chip-empty">none detected</span>`;
    return;
  }
  properNounsEl.innerHTML = nouns
    .map((n) => `<span class="chip">${escapeHtml(n)}</span>`)
    .join("");
}

async function runAnalysis() {
  const text = inputText.value;
  if (!text.trim()) {
    statusText.textContent = "Type something first.";
    return;
  }
  statusText.textContent = "scanning…";
  analyzeBtn.disabled = true;

  try {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Analysis failed");

    renderAnnotated(text, data.entities);
    renderStats(data.stats);
    renderSentiment(data.sentiment);
    renderFrequency(data.word_frequency);
    renderProperNouns(data.proper_nouns);

    statusText.textContent = `done — ${data.entities.length} pattern match(es) found`;
  } catch (err) {
    statusText.textContent = "Error: " + err.message;
  } finally {
    analyzeBtn.disabled = false;
  }
}

analyzeBtn.addEventListener("click", runAnalysis);

// ---- Chat ----

const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const chatLog = document.getElementById("chat-log");

function appendMessage(role, text) {
  const div = document.createElement("div");
  div.className = `chat-msg ${role}`;
  div.innerHTML = `<span class="chat-tag">${role}</span>${escapeHtml(text)}`;
  chatLog.appendChild(div);
  chatLog.scrollTop = chatLog.scrollHeight;
}

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;
  appendMessage("user", message);
  chatInput.value = "";

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const data = await res.json();
    appendMessage("bot", data.reply || data.error || "…");
  } catch (err) {
    appendMessage("bot", "Connection error — is the server running?");
  }
});

// Run once on load with the sample text already in the console.
window.addEventListener("DOMContentLoaded", runAnalysis);
