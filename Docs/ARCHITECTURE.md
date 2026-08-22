# PulseGuard Architecture

## System Overview

PulseGuard is an AI-driven real-time social sentiment monitoring system that ingests social media posts, classifies sentiment and emotion using transformer models, detects negative spikes, generates AI incident summaries, and enables team collaboration.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                        React Frontend (Vite)                         │
│   Dashboard │ Incidents │ Feed │ Live Analyzer │ Keyword Manager     │
│   Recharts (sentiment trend) │ Nivo (emotion heatmap)               │
└────────────────────────────────┬────────────────────────────────────┘
                                 │ HTTP / WebSocket (Supabase Realtime)
┌────────────────────────────────▼────────────────────────────────────┐
│                     FastAPI Backend (Python)                          │
│                                                                      │
│  ┌──────────┐  ┌──────────────┐  ┌────────────┐  ┌──────────────┐ │
│  │ Ingestion│  │ AI Engine    │  │ Spike      │  │ AI Narrator  │ │
│  │ Pipeline │─▶│ (dual model) │  │ Detector   │─▶│ (OpenRouter) │ │
│  └──────────┘  └──────┬───────┘  └─────┬──────┘  └──────────────┘ │
│                        │                │                            │
│         ┌──────────────▼────────────────▼─────────────────┐        │
│         │           Persistence Layer (db.py)              │        │
│         │  Supabase (primary) │ SQLite (fallback)          │        │
│         └──────────────────────────────────────────────────┘        │
└──────────────────────────────────────────────────────────────────────┘
                                 │
         ┌───────────────────────┼───────────────────────────┐
         ▼                       ▼                           ▼
┌─────────────────┐  ┌────────────────────┐  ┌─────────────────────┐
│  HF Inference   │  │  HF Inference      │  │  OpenRouter Free    │
│  (Sentiment)    │  │  (Emotion)         │  │  (Text Generation)  │
│  twitter-roberta│  │  distilroberta-emo  │  │  mistral-7b-instruct│
└─────────────────┘  └────────────────────┘  └─────────────────────┘
```

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | React 18 + TypeScript + Vite | Dashboard SPA |
| Styling | TailwindCSS v4 | Utility-first dark theme |
| Charts | Recharts + Nivo | Sentiment trends + Emotion heatmap |
| Backend | Python 3.13 + FastAPI | REST API + background jobs |
| AI (Sentiment) | HF Inference API (twitter-roberta) | 3-class sentiment classification |
| AI (Emotion) | HF Inference API (distilroberta-emotion) | 7-class emotion detection |
| AI (Narrator) | OpenRouter (Mistral-7B free) | Incident summary generation |
| AI (Fallback) | VADER + domain crisis lexicon | Offline sentiment analysis |
| Database | Supabase (PostgreSQL) / SQLite | Persistence + Realtime |
| Scheduler | APScheduler | Background spike detection (60s) |
| Deployment | Vercel | Frontend hosting + serverless |

## Data Flow

1. **Ingestion**: Posts arrive via `/api/ingest` (batch) or `/api/ingest/mock` (simulation)
2. **Keyword Filter**: Only posts matching tracked keywords proceed
3. **Dual AI Classification**: Sentiment + Emotion models called in parallel via HF API
4. **Storage**: Results stored in Supabase/SQLite with full metadata
5. **Spike Detection**: Background job every 60s compares 15min negative rate vs 2hr baseline
6. **AI Narrator**: When spike detected, negative posts fed to Mistral-7B for 2-sentence summary
7. **Realtime Push**: Supabase Realtime notifies frontend of new posts/incidents
8. **Dashboard**: Frontend renders KPIs, trends, emotion heatmap, incident board

## Key Design Decisions

1. **Dual model with fallback**: System always works (VADER offline) but upgrades to HF when configured
2. **Supabase + SQLite**: Demo runs anywhere without cloud deps, upgrades seamlessly to production
3. **Composite spike detection**: z-score + moving average + minimum volume threshold prevents false positives
4. **Emotion-guided priority**: Anger = respond fast, Fear = security escalation
5. **AI explainability**: Every classification returns contributing tokens and confidence scores
