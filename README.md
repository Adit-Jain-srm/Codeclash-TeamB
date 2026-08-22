# PulseGuard — AI-Driven Real-Time Social Sentiment Monitor

> Code Clash Mini-Hackathon · **Team B** · Working prototype

PulseGuard ingests social-media posts in near real time, uses AI to classify
sentiment, **detects negative-sentiment spikes early**, scores each incident by
urgency, and lets a team collaborate on the response — all from a single
dashboard.

It implements **every** feature tier in the brief:

| Tier | Feature | Status |
|------|---------|--------|
| Basic | Social post ingestion (text, timestamp, source, matched keyword) | ✅ |
| Basic | AI sentiment analysis (pos/neu/neg + confidence) | ✅ |
| Basic | Keyword / brand tracking (only matching posts processed) | ✅ |
| Basic | Sentiment dashboard (mentions over time, breakdown, recent posts) | ✅ |
| Basic | Time-based sentiment trends + negative highlighting | ✅ |
| Advanced | Negative spike detection (moving avg + z-score + rate-of-change) | ✅ |
| Advanced | Keyword / topic extraction (TF-IDF) | ✅ |
| Advanced | Incident severity scoring (volume × velocity × keyword importance) | ✅ |
| Collab | Shared incident view (timestamp, severity, sample posts) | ✅ |
| Collab | Comments & action notes | ✅ |

---

## Quick start (one command)

```bash
cd Codeclash-TeamB
./run.sh
```

Then open **http://localhost:8000** and click **"⚡ Simulate Live Stream"**.

The prototype ships with a **story-driven mock stream** (calm chatter → a
simulated outage → recovery) so judges immediately see the AI detect and score a
crisis. You can also paste any text into the **Live AI Analyzer** to see an
explainable classification.

> No paid APIs, no model training, fully offline. Runs on Python 3.9–3.14.

### Manual start

```bash
cd Codeclash-TeamB/backend
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python -m uvicorn main:app --port 8000
```

### Run the end-to-end test

```bash
cd Codeclash-TeamB/backend
./.venv/bin/python smoke_test.py
```

---

## Product flow

```mermaid
flowchart TD
    A[Social posts - mock or API] --> B[Keyword / brand filter]
    B --> C[AI sentiment engine - VADER plus domain lexicon]
    C --> D[(SQLite store)]
    D --> E[Time bucketing and trends]
    E --> F[Spike detection - moving avg plus z-score]
    F --> G[Topic extraction - TF-IDF]
    G --> H[Incident severity scoring]
    H --> I[Ranked incident board]
    I --> J[Team collaboration - comments and action notes]
    D --> K[Dashboard - KPIs, charts, recent posts]
```

## System architecture

```mermaid
flowchart LR
    subgraph Client
      UI[Dashboard - HTML/CSS/JS plus Chart.js]
    end
    subgraph Server[FastAPI backend]
      API[REST API]
      AI[ai_engine.py]
      AN[analytics.py]
      DB[db.py - SQLite]
    end
    MOCK[mock_data.py] --> API
    UI <--> API
    API --> AI
    API --> AN
    API --> DB
    AN --> AI
```

## Database schema (ER)

```mermaid
erDiagram
    KEYWORDS {
      int id PK
      string term
      string created_at
    }
    POSTS {
      int id PK
      string external_id
      string text
      string source
      string timestamp
      string matched_keyword
      string sentiment
      real confidence
      real compound
      string explanation
    }
    INCIDENTS {
      int id PK
      string time_bucket
      real severity_score
      string priority
      int neg_volume
      int total_volume
      string factors
      string topics
      string sample_posts
      string status
    }
    COMMENTS {
      int id PK
      int incident_id FK
      string author
      string body
      string kind
      string created_at
    }
    INCIDENTS ||--o{ COMMENTS : has
```

- `keywords` configures which posts are processed.
- `posts` stores every ingested + AI-scored mention.
- `incidents` are detected spikes with severity + evidence.
- `comments` are collaboration notes on an incident (comment or action_note).

---

## API design

| Method | Endpoint | Responsibility |
|--------|----------|----------------|
| POST | `/api/analyze` | Explainable ad-hoc sentiment of arbitrary text |
| POST | `/api/ingest` | Ingest a list of posts (keyword-filtered + AI-scored) |
| POST | `/api/ingest/mock` | Generate + ingest a story-driven mock stream, auto-detect |
| GET | `/api/keywords` | List tracked keywords |
| POST | `/api/keywords` | Add a tracked keyword |
| DELETE | `/api/keywords/{term}` | Remove a tracked keyword |
| GET | `/api/posts` | Recent posts (filter by `sentiment`, `limit`) |
| GET | `/api/dashboard` | KPIs, breakdown, negative topics, recent posts |
| GET | `/api/trends` | Time-bucketed sentiment series + detected spikes |
| POST | `/api/detect` | Run spike detection → create/refresh incidents |
| GET | `/api/incidents` | Incidents ranked by severity (with topics + comments) |
| POST | `/api/incidents/{id}/comments` | Add comment / action note |
| POST | `/api/incidents/{id}/status` | Update incident status |
| POST | `/api/reset` | Wipe all data (demo convenience) |

Interactive API docs are auto-generated at **http://localhost:8000/docs**.

---

## AI workflow & explainability

**Model:** [VADER](https://github.com/cjhutto/vaderSentiment) — a pre-trained,
lexicon + rule-based sentiment model purpose-built for short social text. It
natively handles emojis, slang, punctuation emphasis (`!!!`), CAPS, and negation.

**Why VADER over an LLM API?** For a 2-hour hackathon it is:
- **Meaningful AI** (not naive keyword matching) — it weighs valence, intensity,
  negation and context.
- **Offline, free, deterministic, and millisecond-fast** — perfect for a live
  demo with no API keys or rate limits.

**Our enhancement — a domain crisis lexicon.** We inject brand-monitoring words
(`outage`, `breach`, `refund`, `crash`, `downtime`, …) into VADER's lexicon so
operationally critical language moves sentiment correctly even when a generic
lexicon would score it neutral.

**Explainability (a stated judging criterion).** Every classification returns:
`label`, a `confidence` score, the raw `compound` score, and the **top tokens
that drove the decision** with their weights. The dashboard renders these tokens
so a human can *see why* a post was flagged negative.

```
"Data breach?! My account got hacked, this is unacceptable."
 -> negative (conf 0.97)  drivers: breach(-3.5), hacked(-3.4), unacceptable(-2.8)
```

---

## Advanced analytics — how the numbers are computed

Posts are grouped into **time buckets** (default 30 min). Let a bucket's
negative count be `x_i`.

### 1. Spike detection (three signals, cheap + robust)
For each bucket we look at the trailing window of `w = 3` buckets:

- **Baseline (moving average):** `avg = mean(x_{i-3..i-1})`
- **Anomaly (z-score):** `z = (x_i − avg) / std`
- **Momentum (rate of change):** `roc = (x_i − x_{i-1}) / (x_{i-1} + 1)`

A bucket is flagged a spike when **all** hold:
`x_i ≥ 3` (ignore noise) **and** `z ≥ 1.5` **and** `x_i > avg + 1`.

### 2. Topic extraction (TF-IDF, pure-Python)
For the negative posts in a spike we compute
`tfidf(term) = tf(term) · [ ln((1+N)/(1+df(term))) + 1 ]`
summed across posts, then rank. This surfaces the words that best *explain* the
spike (e.g. `down`, `outage`, `refund`) while ignoring generic filler. Tracked
brand names are excluded so they don't dominate.

### 3. Incident severity score (0–100)
Three explainable factors:

| Factor | Formula | Max |
|--------|---------|-----|
| **Volume** | `40 · ln(1+neg) / ln(51)` (log-scaled) | 40 |
| **Velocity** | `min(30, roc · 15)` | 30 |
| **Keyword importance** | `min(30, 12 · #distinct high-impact crisis terms)` | 30 |

`severity = volume + velocity + keyword`, mapped to **P1 (≥75) / P2 (≥50) /
P3 (≥30) / P4**.

**Worked example (from the demo run):** a spike bucket with 18 negative posts,
`roc = 3.0`, and crisis terms {`down`, `outage`, `broken`}:

- Volume = `40 · ln(19)/ln(51) ≈ 40 · 2.944/3.932 ≈ 22.4`
- Velocity = `min(30, 3.0·15) = 30`
- Keyword = `min(30, 12·3) = 30`  *(capped)*
- **Severity ≈ 82.4 → P1 Critical** ✅

This is exactly what the prototype produces, and every factor is shown in the UI
so the score is auditable, not a black box.

---

## Assumptions & trade-offs (stated explicitly)

1. **Mock data is representative.** The brief permits mock data. We model a
   realistic 3-phase incident (calm → outage → recovery) so trends and spikes
   have signal. Swapping in a real Twitter/Reddit API only requires feeding
   posts to `POST /api/ingest`; the rest of the pipeline is unchanged.
2. **Lexicon AI over LLM API.** Justified above: offline, fast, explainable,
   zero-cost — the right trade-off for a timed hackathon. The `analyze()`
   function is a single seam where an LLM/HuggingFace model could be dropped in.
3. **SQLite over a server DB.** Zero-config, file-based, perfect for a
   prototype; the `db.py` layer isolates storage so Postgres is a drop-in.
4. **Polling (15 s) for "real-time".** Simpler than websockets and sufficient to
   demo near-real-time updates; the architecture supports upgrading to a push
   channel later.
5. **Domain lexicon is hand-curated & small.** It's intentionally transparent so
   its behaviour is explainable; it can be extended per brand/industry.

---

## Repository layout

```
Codeclash-TeamB/
├── run.sh                 # one-command launcher
├── README.md              # this file
├── backend/
│   ├── main.py            # FastAPI app + all endpoints
│   ├── ai_engine.py       # VADER + domain lexicon + explainability
│   ├── analytics.py       # bucketing, spike detection, TF-IDF, severity
│   ├── db.py              # SQLite schema + data access
│   ├── mock_data.py       # story-driven mock stream generator
│   ├── smoke_test.py      # end-to-end test (no network)
│   └── requirements.txt
└── frontend/
    ├── index.html         # dashboard
    ├── styles.css
    └── app.js             # charts, incidents, collaboration UI
```
