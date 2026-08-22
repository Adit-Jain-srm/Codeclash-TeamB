const API = "";
let trendChart, donutChart;

const $ = (id) => document.getElementById(id);
const api = async (path, opts) => {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  return res.json();
};

// ---------------------------------------------------------------- keywords
async function loadKeywords() {
  const { keywords } = await api("/api/keywords");
  const box = $("keywordChips");
  box.innerHTML = "";
  keywords.forEach((k) => {
    const chip = document.createElement("div");
    chip.className = "chip";
    chip.innerHTML = `🔎 <b>${k}</b> <span class="x" data-k="${k}">×</span>`;
    box.appendChild(chip);
  });
  box.querySelectorAll(".x").forEach((x) =>
    x.addEventListener("click", async () => {
      await api("/api/keywords/" + encodeURIComponent(x.dataset.k), { method: "DELETE" });
      loadKeywords();
    })
  );
}

$("addKeywordBtn").addEventListener("click", async () => {
  const term = $("keywordInput").value.trim();
  if (!term) return;
  await api("/api/keywords", { method: "POST", body: JSON.stringify({ term }) });
  $("keywordInput").value = "";
  loadKeywords();
});

// ---------------------------------------------------------------- dashboard
async function loadDashboard() {
  const d = await api("/api/dashboard");
  $("kpiTotal").textContent = d.total_mentions;
  $("kpiPos").textContent = d.sentiment_breakdown.positive;
  $("kpiNeu").textContent = d.sentiment_breakdown.neutral;
  $("kpiNeg").textContent = d.sentiment_breakdown.negative;
  $("kpiInc").textContent = d.open_incidents;

  // alert banner
  const banner = $("alertBanner");
  if (d.negative_ratio >= 0.35 && d.total_mentions > 5) {
    banner.classList.remove("hidden");
    banner.innerHTML = `⚠️ Elevated negative sentiment: <b>${Math.round(
      d.negative_ratio * 100
    )}%</b> of recent mentions are negative. ${d.open_incidents} open incident(s) need attention.`;
  } else {
    banner.classList.add("hidden");
  }

  // topics
  const topics = $("topics");
  topics.innerHTML = d.trending_negative_topics.length
    ? d.trending_negative_topics
        .map((t) => `<span class="topic"><b>${t.term}</b> · ${t.score}</span>`)
        .join("")
    : `<span class="hint">No negative topics yet.</span>`;

  renderDonut(d.sentiment_breakdown);
  renderPosts(d.recent_posts);
}

function renderPosts(posts) {
  const box = $("posts");
  box.innerHTML = posts
    .map(
      (p) => `
    <div class="post ${p.sentiment}">
      <div class="bar"></div>
      <div>
        <p>${escapeHtml(p.text)}</p>
        <div class="meta">
          <span class="badge ${p.sentiment}">${p.sentiment}</span>
          <span>📡 ${p.source}</span>
          <span>🕒 ${fmt(p.timestamp)}</span>
          <span>🎯 ${p.confidence ?? "-"}</span>
        </div>
      </div>
    </div>`
    )
    .join("");
}

// ---------------------------------------------------------------- charts
function renderDonut(b) {
  const data = [b.positive, b.neutral, b.negative];
  if (donutChart) {
    donutChart.data.datasets[0].data = data;
    donutChart.update();
    return;
  }
  donutChart = new Chart($("donutChart"), {
    type: "doughnut",
    data: {
      labels: ["Positive", "Neutral", "Negative"],
      datasets: [{ data, backgroundColor: ["#34d399", "#fbbf24", "#f87171"], borderWidth: 0 }],
    },
    options: {
      cutout: "68%",
      plugins: { legend: { labels: { color: "#93a0c2" } } },
    },
  });
}

async function loadTrends() {
  const { series, spikes } = await api("/api/trends");
  const labels = series.map((s) => fmt(s.time, true));
  const spikeTimes = new Set(spikes.map((s) => s.time));
  const negPointColors = series.map((s) =>
    spikeTimes.has(s.time) ? "#ff3b3b" : "#f87171"
  );
  const negPointRadius = series.map((s) => (spikeTimes.has(s.time) ? 7 : 3));

  const datasets = [
    ds("Positive", series.map((s) => s.positive), "#34d399"),
    ds("Neutral", series.map((s) => s.neutral), "#fbbf24"),
    {
      label: "Negative",
      data: series.map((s) => s.negative),
      borderColor: "#f87171",
      backgroundColor: "rgba(248,113,113,.15)",
      pointBackgroundColor: negPointColors,
      pointRadius: negPointRadius,
      tension: 0.35,
      fill: true,
    },
  ];

  if (trendChart) {
    trendChart.data.labels = labels;
    trendChart.data.datasets = datasets;
    trendChart.update();
    return;
  }
  trendChart = new Chart($("trendChart"), {
    type: "line",
    data: { labels, datasets },
    options: {
      responsive: true,
      interaction: { intersect: false, mode: "index" },
      scales: {
        x: { ticks: { color: "#93a0c2" }, grid: { color: "#1e2748" } },
        y: { ticks: { color: "#93a0c2" }, grid: { color: "#1e2748" }, beginAtZero: true },
      },
      plugins: { legend: { labels: { color: "#93a0c2" } } },
    },
  });
}

const ds = (label, data, color) => ({
  label,
  data,
  borderColor: color,
  backgroundColor: color + "22",
  pointRadius: 2,
  tension: 0.35,
});

// ---------------------------------------------------------------- incidents
async function loadIncidents() {
  const { incidents } = await api("/api/incidents");
  const box = $("incidents");
  if (!incidents.length) {
    box.innerHTML = `<span class="hint">No incidents detected. Simulate a stream to see spike detection in action.</span>`;
    return;
  }
  box.innerHTML = incidents.map(renderIncident).join("");
  box.querySelectorAll(".incident-head").forEach((h) =>
    h.addEventListener("click", () =>
      h.nextElementSibling.classList.toggle("open")
    )
  );
  box.querySelectorAll(".comment-form").forEach((f) => {
    f.querySelector("button").addEventListener("click", async () => {
      const id = f.dataset.id;
      const author = f.querySelector(".c-author").value.trim() || "Anonymous";
      const body = f.querySelector(".c-body").value.trim();
      const kind = f.querySelector(".c-kind").value;
      if (!body) return;
      await api(`/api/incidents/${id}/comments`, {
        method: "POST",
        body: JSON.stringify({ author, body, kind }),
      });
      loadIncidents();
    });
  });
}

function renderIncident(i) {
  const pclass = i.priority.startsWith("P1")
    ? "p1"
    : i.priority.startsWith("P2")
    ? "p2"
    : i.priority.startsWith("P3")
    ? "p3"
    : "p4";
  const topics = i.topics
    .slice(0, 5)
    .map((t) => `<span class="topic"><b>${t.term}</b></span>`)
    .join(" ");
  const samples = i.sample_posts
    .map((s) => `<div class="sample">“${escapeHtml(s)}”</div>`)
    .join("");
  const comments = (i.comments || [])
    .map(
      (c) =>
        `<div class="comment"><span class="who">${escapeHtml(c.author)}</span>
         <span class="kind">${c.kind === "action_note" ? "action note" : "comment"}</span>
         <div>${escapeHtml(c.body)}</div></div>`
    )
    .join("");

  return `
  <div class="incident">
    <div class="incident-head">
      <div style="display:flex;align-items:center;gap:14px">
        <span class="sev">${i.severity_score}</span>
        <span class="prio ${pclass}">${i.priority}</span>
        <span class="hint">🕒 ${fmt(i.time_bucket)} · ${i.neg_volume} negative posts</span>
      </div>
      <span class="hint">▼ details</span>
    </div>
    <div class="incident-body">
      <div class="factors">
        <div class="factor">Volume<b>${i.factors.volume}</b></div>
        <div class="factor">Velocity<b>${i.factors.velocity}</b></div>
        <div class="factor">Keyword Impact<b>${i.factors.keyword_importance}</b></div>
        <div class="factor">Status<b>${i.status}</b></div>
      </div>
      <div style="margin-bottom:10px">${topics}</div>
      ${samples}
      <div class="comments">
        <div class="hint">Collaboration</div>
        ${comments || '<div class="hint">No comments yet.</div>'}
        <div class="comment-form" data-id="${i.id}">
          <input class="c-author" placeholder="Your name" />
          <input class="c-body" placeholder="Add a comment or action note…" />
          <select class="c-kind">
            <option value="comment">Comment</option>
            <option value="action_note">Action Note</option>
          </select>
          <button class="btn primary">Post</button>
        </div>
      </div>
    </div>
  </div>`;
}

// ---------------------------------------------------------------- live analyzer
$("analyzeBtn").addEventListener("click", async () => {
  const text = $("analyzeInput").value.trim();
  if (!text) return;
  const r = await api("/api/analyze", {
    method: "POST",
    body: JSON.stringify({ text }),
  });
  const tokens = r.explanation.length
    ? r.explanation
        .map(
          (t) =>
            `<span class="token ${t.weight > 0 ? "pos" : "neg"}">${t.token} (${t.weight})</span>`
        )
        .join("")
    : '<span class="hint">No strong sentiment tokens detected.</span>';
  $("analyzeResult").innerHTML = `
    <span class="badge ${r.label}">${r.label.toUpperCase()}</span>
    <span class="hint"> confidence ${r.confidence} · compound ${r.compound}</span>
    <div style="margin-top:8px">${tokens}</div>`;
});

// ---------------------------------------------------------------- actions
$("mockBtn").addEventListener("click", async () => {
  // Use the brand typed in the keyword box; fall back to a tracked keyword,
  // then prompt, so the demo always talks about YOUR brand.
  let brand = $("keywordInput").value.trim();
  if (!brand) {
    const { keywords } = await api("/api/keywords");
    brand = keywords[0] || "";
  }
  if (!brand) {
    brand = (prompt("Which brand should the simulated stream be about?", "nimbuspay") || "").trim();
    if (!brand) return;
  }
  $("mockBtn").textContent = "⏳ Streaming…";
  await api("/api/ingest/mock", {
    method: "POST",
    body: JSON.stringify({ brand, hours: 6 }),
  });
  $("keywordInput").value = "";
  $("mockBtn").textContent = "⚡ Simulate Live Stream";
  await refreshAll();
});

$("refreshBtn").addEventListener("click", refreshAll);
$("resetBtn").addEventListener("click", async () => {
  await api("/api/reset", { method: "POST" });
  refreshAll();
});

async function refreshAll() {
  await Promise.all([loadDashboard(), loadTrends(), loadIncidents(), loadKeywords()]);
}

// ---------------------------------------------------------------- utils
function fmt(iso, short = false) {
  const d = new Date(iso);
  if (isNaN(d)) return iso;
  return short
    ? d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : d.toLocaleString([], { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}
function escapeHtml(s) {
  return (s || "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
}

// auto-refresh dashboard every 15s to feel "real-time"
refreshAll();
setInterval(loadDashboard, 15000);
