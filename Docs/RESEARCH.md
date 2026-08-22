# Research Synthesis: AI-Driven Social Sentiment Monitor

## Phase 1: Competitor Landscape Analysis

### Competitors Studied

| Tool | Target | Key Differentiator | Pricing |
|------|--------|-------------------|---------|
| Brandwatch | Enterprise analysts | 100M+ sources, 15yr history, emotion distribution (6 classes), logo recognition | ~$50K/yr |
| Brand24 | SMBs/startups | Reputation Score, storm alerts, 108 languages, influencer scoring | $199-699/mo |
| Hootsuite (Lumen) | Marketing teams | Integrated publishing + listening, AI peak detection, sarcasm detection | $99+/mo |
| Sprout Social | Mid-size teams | Spike alerts with sensitivity config, Smart Inbox routing, Slack/email alerts | $79+/mo |
| Mention | PR teams | Real-time Boolean alerts, competitor benchmarking, influencer identification | $41-179/mo |

### Key Patterns Across All Competitors

1. **Emotion distribution > simple sentiment** -- Brandwatch shows anger/disgust/fear/joy/sadness/surprise. Our 7-class emotion model directly matches this enterprise-grade feature.
2. **Spike/storm alerts** -- Every competitor has this. Brand24 calls them "storm alerts", Sprout has "Listening Spike Alerts" with configurable sensitivity. Our moving-average spike detection is on par.
3. **AI-generated summaries** -- Hootsuite's Lumen generates conversation summaries for peaks. Our AI Incident Narrator directly competes with this $50K+ feature.
4. **Reputation/health scoring** -- Brand24's "Reputation Score" is a single number. We can replicate this with a composite sentiment health metric.
5. **Source diversity matters** -- All tools emphasize multi-platform monitoring (Twitter, Reddit, news, forums). Our mock data should simulate multiple sources.

### Gaps We Can Exploit (Hackathon Advantage)

- None of these tools offer **emotion-guided response priority** (anger → fast response, fear → escalate)
- None combine incident narration with emotion context in a single view
- None are open-source or developer-friendly (all are SaaS black boxes)

---

## Phase 2: UX Design Research

### Dashboard Layout Principles (from Pencil & Paper, Vitaly Friedman)

1. **Top-left = most important KPI** -- Net sentiment score + delta
2. **Progressive disclosure** -- Overview first, drill-down on click
3. **Card-based modular layout** -- Group related charts in cards
4. **Deltas everywhere** -- Show change from previous period, not just current value
5. **Hover for details** -- Keep charts clean, reveal data on interaction
6. **Global filters** -- Time range, keyword, source as persistent top bar

### Sentiment Dashboard Specific UX (from Captapi Developer Guide)

Recommended first-screen panels:
| Panel | What It Answers |
|-------|----------------|
| Net sentiment over time | Direction of change |
| Sentiment volume | Is the shift from few loud posts or broad conversation? |
| Top drivers | Keywords attached to strongest positive/negative movement |
| Channel split | Is the issue isolated to one platform? |
| Escalation queue | Mentions needing human review due to severity |
| Rising negative topics | What's getting worse right now |

### Anti-Patterns to Avoid

- Don't show donut chart of positive/neutral/negative without volume context
- Don't treat all mentions equally (a review vs a two-word reply)
- Don't use spike alerts based on raw volume alone -- use composite triggers (velocity + source diversity + sentiment shift)
- Don't hide evidence trail -- keep source posts one click away from any metric

### Technology Choice for Frontend

| Option | Verdict |
|--------|---------|
| shadcn/ui + Recharts | **Winner** -- native chart components, copy-paste, Tailwind-native, existing sentiment blocks |
| Tremor | Good alternative but adds another design system |
| Nivo | Needed only for heatmaps (emotion heatmap) |
| Chart.js | Canvas-based, harder to style with Tailwind |

**Decision**: Use **shadcn/ui + Recharts** for most charts, add **Nivo** for the emotion heatmap only.

---

## Phase 3: Architecture Research

### Reference Architectures Studied

1. **AkhileshMalthi/real-time-sentiment-analysis-platform** -- Redis Streams + Worker + PostgreSQL + WebSocket. Sub-second latency. 6 microservices.
2. **ShantnuKaushal/TweetCheck** -- Kafka + BERT Worker + Redis + FastAPI WebSocket + Next.js. Includes lag monitoring.
3. **RisingWave streaming SQL** -- Kafka → streaming database → materialized views. SQL-only pipeline.
4. **Niraj-Vichare/social-media-analysis** -- PyFlink + gRPC microservices in parallel. Fan-out enrichment.

### Architecture Decision for Our Hackathon

Given time constraints, we use a **simplified but production-patterned architecture**:

```
Mock Generator → FastAPI Ingestion → [Sentiment + Emotion inference] → Supabase (PostgreSQL)
                                                                              ↓
Background Job (APScheduler) → Spike Detection → Incident Creation → AI Narrator (OpenRouter)
                                                                              ↓
React Frontend ← Supabase Realtime (WebSocket) ← posts/incidents tables
```

**Why this works for a hackathon**:
- Supabase provides the message bus (Realtime), database, and auth in one service
- No Kafka/Redis to set up -- Supabase Realtime subscriptions give us WebSocket push for free
- FastAPI background tasks + APScheduler give us the "worker" pattern without microservices overhead
- The architecture still demonstrates all the right patterns (event-driven, async inference, real-time push)

### Key Technical Decisions from Research

1. **Async inference** -- Use `httpx.AsyncClient` for HF API calls. Don't block the ingestion endpoint.
2. **Batch processing** -- Ingest posts in batches of 10-50 for efficiency. HF API supports batch inputs.
3. **Composite spike detection** -- Don't just threshold on count. Use: negative_rate_15min / negative_rate_2hr > 2.0 AND negative_count_15min > 5 (minimum volume to avoid false positives from low traffic)
4. **Confidence filtering** -- Only classify sentiment when confidence > 0.5. Below that, mark as "uncertain" for human review.
5. **Supabase Realtime** -- Enable replication on `posts` and `incidents` tables for instant frontend updates.

---

## Actionable Recommendations Applied to Plan

1. **Frontend**: Switch from plain Recharts to shadcn/ui + Recharts (built-in components) + Nivo (heatmap)
2. **Dashboard layout**: Follow the top-left KPI → trend → detail → incident pattern
3. **Spike detection**: Use composite trigger (rate + minimum volume + source diversity)
4. **AI Narrator prompt**: Include emotion distribution in the prompt for richer summaries
5. **Mock data**: Simulate multiple sources (Twitter, Reddit, HackerNews) with realistic volume patterns including controlled bursts
6. **Health score**: Add a single "Brand Health" number (0-100) derived from weighted sentiment + volume + trend direction
