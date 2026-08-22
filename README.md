# PulseGuard — AI-Driven Real-Time Social Sentiment Monitor

A production-grade social sentiment monitoring system that uses multiple AI models to classify sentiment, detect emotions, identify negative spikes, and generate actionable incident summaries for team collaboration.

---

## Hackathon Deliverables

### 1. Problem Understanding & Product Flow

```
User configures keywords → System ingests posts → AI classifies sentiment + emotion
    → Dashboard shows trends → Spike detector fires → AI generates incident summary
    → Team collaborates (comments/actions) → Issue resolved
```

**Target Users**: Social Media Managers, Product Teams, PR/Marketing, Startup Founders

**Problem Solved**: Early detection of negative sentiment spikes before they become PR crises, with actionable AI-generated insights that tell teams what happened, how severe it is, and what emotion is driving it.

### 2. Database Schema (ER Diagram)

```mermaid
erDiagram
    keywords {
        uuid id PK
        text term UK
        text brand_name
        boolean is_active
        timestamptz created_at
    }
    posts {
        uuid id PK
        text content
        text source
        timestamptz posted_at
        text matched_keyword
        text sentiment
        float confidence
        text emotion
        float emotion_confidence
        float compound
        jsonb explanation
    }
    incidents {
        uuid id PK
        timestamptz time_bucket
        float severity_score
        text priority
        integer neg_volume
        text ai_summary
        text dominant_emotion
        text status
        jsonb factors
        jsonb topics
    }
    comments {
        uuid id PK
        uuid incident_id FK
        text author
        text body
        text kind
        timestamptz created_at
    }
    keywords ||--o{ posts : "filters"
    incidents ||--o{ comments : "has"
```

### 3. API Design — See [docs/API.md](Docs/API.md)

| Method | Endpoint | Responsibility |
|--------|----------|---------------|
| POST | /api/ingest | Batch post ingestion + AI classification |
| POST | /api/ingest/mock | Story-driven crisis simulation |
| POST | /api/analyze | Ad-hoc explainable AI analysis |
| GET | /api/dashboard | KPIs + sentiment breakdown + emotions |
| GET | /api/dashboard/emotions | Emotion time-series for heatmap |
| GET | /api/trends | Time-bucketed trends + spike markers |
| GET/POST/DEL | /api/keywords | Keyword/brand CRUD |
| GET | /api/incidents | Ranked incidents with AI summaries |
| POST | /api/incidents/{id}/comments | Team collaboration |
| POST | /api/detect | Manual spike detection trigger |
| GET | /api/health | Service health + active AI engines |

### 4. System Architecture — See [docs/ARCHITECTURE.md](Docs/ARCHITECTURE.md)

```
React Dashboard (Vite + Recharts + Tailwind)
         │ REST API + Supabase Realtime
         ▼
FastAPI Backend (Python 3.13)
  Ingestion → AI Engine → Spike Detector → AI Narrator → DB
     │              │                 │
     ▼              ▼                 ▼
 HF Sentiment   HF Emotion      OpenRouter LLM
 (RoBERTa)     (DistilRoBERTa)  (Mistral-7B free)
```

### 5. AI Workflow — See [docs/AI_WORKFLOW.md](Docs/AI_WORKFLOW.md)

**Multi-model pipeline** (3 AI models orchestrated):
1. **Sentiment**: HF `twitter-roberta-base-sentiment-latest` (positive/neutral/negative)
2. **Emotion**: HF `emotion-english-distilroberta-base` (7 Ekman classes)
3. **Narrator**: OpenRouter `mistral-7b-instruct:free` (incident summaries)
4. **Fallback**: VADER + domain crisis lexicon (always-available offline)

### 6. Demo

**Two frontends available:**
- `frontend/` — Original Chart.js dashboard (served by FastAPI at `/`)
- `frontend-v2/` — Upgraded React + Tailwind + Recharts dashboard

**Quick demo**: Start backend → Click "Simulate Crisis" → Watch spike detection + AI narrator in action

---

## Features

### Core (All 5 Mandatory)
- **Social Post Ingestion** — Mock data generator + REST API batch ingestion
- **AI Sentiment Analysis** — HF Inference API (twitter-roberta) with VADER fallback
- **Keyword/Brand Tracking** — Configure keywords, only matching posts processed
- **Sentiment Dashboard** — Real-time charts, KPIs, post feed
- **Time-Based Trends** — Hourly sentiment trends with spike markers

### Advanced (All 3 Optional)
- **Spike Detection** — z-score + moving average + rate-of-change composite trigger
- **Topic Extraction** — TF-IDF over negative posts surfaces trending terms
- **Severity Scoring** — 0-100 score (volume × velocity × keyword importance) with P1-P4 priority

### Collaboration (Both Optional)
- **Shared Incident View** — All detected incidents visible to team with AI summary
- **Comments & Action Notes** — Team members annotate incidents

### Novel Differentiators
- **7-Class Emotion Detection** — anger/fear/disgust/sadness/joy/surprise/neutral
- **AI Incident Narrator** — LLM-generated 2-sentence incident summaries
- **Emotion-Guided Priority** — Response guidance based on dominant emotion

## Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- (Optional) Supabase account
- (Optional) HuggingFace API token
- (Optional) OpenRouter API key

### Backend
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env  # Edit with your API keys (or leave empty for VADER mode)
uvicorn main:app --reload --port 8000
```

### Frontend (React Dashboard)
```bash
cd frontend-v2
npm install
cp .env.example .env  # Set VITE_API_URL=http://localhost:8000
npm run dev
```

### Demo (One Command)
```bash
# Start backend, then hit the simulate endpoint:
curl -X POST http://localhost:8000/api/ingest/mock -H "Content-Type: application/json" -d '{"brand":"nimbuspay","hours":6}'
```

Or click **"Simulate Crisis"** in the dashboard UI.

## Architecture

```
React (Vite) ←─── REST API ───→ FastAPI (Python)
     │                                │
     └── Supabase Realtime ──────────┘
                                      │
                           ┌──────────┼──────────┐
                           ▼          ▼          ▼
                    HF Sentiment  HF Emotion  OpenRouter
                    (roberta)     (distilrob)  (Mistral-7B)
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full architecture diagram.

## AI Models Used

| Model | Purpose | Provider | Cost |
|-------|---------|----------|------|
| cardiffnlp/twitter-roberta-base-sentiment-latest | Sentiment (3-class) | HF Inference API | Free |
| j-hartmann/emotion-english-distilroberta-base | Emotion (7-class) | HF Inference API | Free |
| mistralai/mistral-7b-instruct:free | Incident narration | OpenRouter | Free |
| VADER + domain lexicon | Fallback sentiment | Local | Free |

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/ingest` | Ingest posts (batch) |
| POST | `/api/ingest/mock` | Generate mock crisis data |
| POST | `/api/analyze` | Ad-hoc text analysis |
| GET | `/api/dashboard` | Dashboard stats |
| GET | `/api/dashboard/emotions` | Emotion time series |
| GET | `/api/trends` | Sentiment trends + spikes |
| GET/POST/DELETE | `/api/keywords` | Keyword management |
| GET | `/api/incidents` | Incident board |
| POST | `/api/incidents/{id}/comments` | Add team comment |
| POST | `/api/detect` | Manual spike detection |
| GET | `/api/health` | Service health check |

See [docs/API.md](docs/API.md) for full documentation.

## Documentation

- [Architecture](docs/ARCHITECTURE.md) — System design, data flow, tech stack
- [API Reference](docs/API.md) — All endpoints with request/response examples
- [AI Workflow](docs/AI_WORKFLOW.md) — Model selection, spike detection algorithm, severity scoring
- [Research](docs/RESEARCH.md) — Competitor analysis, UX patterns, design decisions

## Deployment

### Vercel (Frontend)
```bash
vercel --prod
```

### Backend
Deploy via any Python hosting (Railway, Render, Fly.io) or Vercel serverless functions.

## Team

**Code Clash — Team B**

Built for the Code Clash Mini Hackathon, August 22, 2026.
