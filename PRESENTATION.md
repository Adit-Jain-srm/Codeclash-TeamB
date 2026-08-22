# PulseGuard — Pitch Deck (Team B)

> AI-Driven Real-Time Social Sentiment Monitor
> Suggested: **12 slides · ~6–7 min talk + 2 min live demo**

Judging criteria (keep these visible while building each slide):
**Thought clarity · Best use of concepts · Practicality**

---

## Slide 1 — Title / Hook
**PulseGuard**
*Catch a brand crisis before it trends.*

- Team B · Code Clash Mini-Hackathon
- One-line tagline + your logo mark (◉)
- Optional hook stat: "It takes minutes for outrage to trend, but hours for teams to notice."

🎤 *"Every brand lives or dies on social media. Our system is an early-warning radar that spots a sentiment crisis the moment it starts — and tells your team exactly how bad it is and what's driving it."*

---

## Slide 2 — The Problem
Three bullets, one visual:

- A single outage, bug, or bad tweet can snowball into a **PR crisis** in minutes.
- Existing tools show **raw mentions without context**, OR **sentiment without action**.
- By the time a human notices the spike, **the damage is done.**

Visual: a rising red curve of negativity with a clock icon = "detected too late."

🎤 *"The gap isn't data — it's time-to-detection and time-to-action."*

---

## Slide 3 — Our Solution (the one-liner)
**PulseGuard = Detect → Explain → Prioritize → Collaborate**

A pipeline that ingests posts, uses AI to score sentiment, **detects negative spikes early**, scores each incident by urgency, and gives the team one place to respond.

Visual: the 4-word flow as big chevrons.

🎤 *"Not just a dashboard — a decision-making tool."*

---

## Slide 4 — Product Flow (the money slide)
Paste this diagram (renders in most Markdown/Mermaid tools, or screenshot it):

```mermaid
flowchart LR
    A[Posts - real or mock] --> B[Keyword / brand filter]
    B --> C[AI sentiment engine]
    C --> D[(Store)]
    D --> E[Trends over time]
    E --> F[Spike detection]
    F --> G[Topic extraction]
    G --> H[Severity scoring P1-P4]
    H --> I[Incident board + team notes]
```

🎤 Walk left to right in 20 seconds. This is the backbone of your whole talk.

---

## Slide 5 — The AI Brain (how sentiment is calculated)
**Model:** VADER (pre-trained lexicon + rules model, built for social text)
**Our edge:** a **domain crisis lexicon** (outage, breach, refund, crash, downtime…)

How it works (3 steps):
1. Each word carries a valence weight (−4 … +4)
2. VADER combines them, handling **negation, CAPS, "!!!", emojis**
3. Compound score → **positive / neutral / negative** + **confidence**

**Explainability (a judging criterion!):** we return the exact tokens that drove the decision.

Example to show live/on-slide:
> "Data breach?! My account got hacked." → **Negative (0.97)**
> drivers: `breach(-3.5)`, `hacked(-3.4)`, `unacceptable(-2.8)`

🎤 *"This is meaningful AI, not keyword matching — and every call is auditable."*

---

## Slide 6 — Early Warning: Spike Detection
We flag a bucket as a spike only when **all three** agree — robust, cheap, no training:

| Signal | Meaning |
|---|---|
| Moving average | baseline of recent negativity |
| Z-score ≥ 1.5 | statistically abnormal jump |
| Rate-of-change | momentum vs. previous bucket |

Visual: trend chart with a **red dot** on the spike bucket.

🎤 *"Three independent signals means fewer false alarms."*

---

## Slide 7 — From Alert to Priority: Severity Score (0–100)
Every incident is scored on three explainable factors → mapped to **P1–P4** (like on-call):

| Factor | Captures | Max |
|---|---|---|
| Volume (log-scaled) | how many angry posts | 40 |
| Velocity | how fast it's rising | 30 |
| Keyword importance | crisis words present | 30 |

**Worked example (from our real run):** 18 neg posts, roc=3.0, terms {down, outage, broken}
→ Volume 22.4 + Velocity 30 + Keyword 30 = **82.4 → P1 Critical** ✅

🎤 *"Judges love numbers you can defend — every point is traceable."*

---

## Slide 8 — Why Sentiment Is Changing (Topics) + Collaboration
Left: **TF-IDF topic extraction** surfaces the words explaining the spike (down, outage, refund) — brand names excluded so they don't dominate.

Right: **Team collaboration** — shared incident board with severity, sample posts, and **comments / action notes** ("Paging on-call, investigating outage").

🎤 *"See the what, the why, and coordinate the response — in one view."*

---

## Slide 9 — Architecture & Data Model
Two compact diagrams side by side.

```mermaid
flowchart LR
    UI[Dashboard - JS + Chart.js] <--> API[FastAPI]
    API --> AI[ai_engine.py]
    API --> AN[analytics.py]
    API --> DB[(SQLite)]
```

Schema: `keywords` · `posts` · `incidents` 1—* `comments`

Endpoints: 13 REST routes, auto-docs at `/docs`.

🎤 *"Clean separation — the AI is a single swappable seam; storage is a single swappable layer."*

---

## Slide 10 — LIVE DEMO (do this, don't describe it)
Script (90 seconds):
1. Type your brand in the box (e.g. **Tesla**) → click **Simulate Live Stream**
2. Point at KPIs flipping to ~60% negative + the **red spike** on the chart
3. Open the **P1 Critical** incident → show factors, topics, sample posts
4. Post an **action note** to show collaboration
5. Paste any sentence into the **Live Analyzer** → show label + confidence + driver tokens

Backup: a screen recording / screenshots on the slide in case Wi-Fi/laptop fails.

🎤 *"One click takes raw posts to a prioritized, explained, actionable incident."*

---

## Slide 11 — Assumptions & Trade-offs (shows maturity)
- **Mock data** (allowed by brief) — pipeline is real; swap in Twitter/Reddit via one endpoint.
- **Lexicon AI over LLM API** — offline, free, deterministic, explainable → right call for a timed build; `analyze()` is one line to swap for an LLM/HuggingFace model.
- **SQLite + polling** — zero-config prototype; Postgres + websockets are drop-in upgrades.

🎤 *"We optimized for clarity and correctness under a 2-hour constraint, and left clean seams to productionize."*

---

## Slide 12 — Impact, Roadmap & Ask
**Impact:** cut time-to-detection from hours to the next polling cycle; prioritize what matters.
**Roadmap:** live APIs · LLM aspect-based sentiment · Slack/Teams alerts · auto-drafted responses · accuracy dashboard (confusion matrix).
**Close:** *"PulseGuard turns social noise into a ranked action list — so teams respond before a bug becomes a headline."*

Repo: `github.com/Adit-Jain-srm/Codeclash-TeamB` (branch `kc`)

---

## Delivery tips
- **Lead with the demo energy**, back it with the math. Judges remember the P1 82.4 example.
- Assign roles: 1 narrator, 1 demo driver, 1 for Q&A on AI/architecture.
- Rehearse the demo **offline** once (it runs fully offline).
- If asked "is this real AI?" → Slide 5 + the explainability tokens. If asked "accuracy?" → be honest: VADER's paper reports ~96% human agreement on tweets; we surface confidence + explanations, and can add a confusion-matrix eval on our self-labeled mock set.
