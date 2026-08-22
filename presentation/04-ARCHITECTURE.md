# 4. System Architecture

## High-Level Architecture

```mermaid
graph TB
    subgraph frontend [Frontend - React + Vite]
        Dashboard[Dashboard]
        Incidents[Incidents Board]
        Feed[Live Feed]
        Analyzer[AI Analyzer]
    end

    subgraph backend [Backend - FastAPI Python]
        Ingestion[Ingestion Pipeline]
        AIEngine[AI Engine]
        SpikeDetector[Spike Detector]
        Narrator[AI Narrator]
        Scheduler[Background Scheduler]
    end

    subgraph ai [AI Models - All Free Tier]
        HFSentiment[HF: twitter-roberta]
        HFEmotion[HF: distilroberta-emotion]
        OpenRouter[OpenRouter: Mistral-7B]
        VADER[VADER + Crisis Lexicon]
    end

    subgraph storage [Data Layer]
        Supabase[Supabase PostgreSQL]
        SQLite[SQLite Fallback]
        Realtime[Supabase Realtime]
    end

    frontend -->|REST API| backend
    Realtime -->|WebSocket push| frontend
    Ingestion --> AIEngine
    AIEngine --> HFSentiment
    AIEngine --> HFEmotion
    AIEngine -->|fallback| VADER
    Scheduler -->|every 60s| SpikeDetector
    SpikeDetector -->|spike found| Narrator
    Narrator --> OpenRouter
    backend --> Supabase
    backend -->|fallback| SQLite
    Supabase --> Realtime
```

## Data Flow

```mermaid
sequenceDiagram
    participant U as User/Mock
    participant API as FastAPI
    participant AI as AI Engine
    participant HF as HuggingFace
    participant DB as Database
    participant BG as Background Job
    participant LLM as OpenRouter

    U->>API: POST /api/ingest (posts)
    API->>API: Keyword filter
    API->>AI: Classify text
    AI->>HF: Sentiment + Emotion (parallel)
    HF-->>AI: negative (0.95) + anger (0.85)
    AI-->>API: Result + VADER explanation
    API->>DB: Store post
    DB-->>U: Realtime update (WebSocket)

    Note over BG: Every 60 seconds
    BG->>DB: Query last 15min posts
    BG->>BG: z-score + moving avg
    BG->>BG: Spike detected!
    BG->>LLM: Summarize negative posts
    LLM-->>BG: 2-sentence incident report
    BG->>DB: Create incident (P1, AI summary)
    DB-->>U: Incident alert pushed
```

## Tech Stack

```mermaid
graph LR
    subgraph client [Client]
        React[React 18 + TS]
        Tailwind[TailwindCSS]
        Recharts[Recharts]
    end

    subgraph server [Server]
        FastAPI[FastAPI]
        APScheduler[APScheduler]
        Pydantic[Pydantic]
    end

    subgraph models [AI Models]
        M1["Sentiment<br/>twitter-roberta<br/>72.6% F1"]
        M2["Emotion<br/>distilroberta<br/>66% acc"]
        M3["Narrator<br/>Mistral-7B<br/>free"]
        M4["Fallback<br/>VADER<br/>offline"]
    end

    subgraph infra [Infrastructure]
        Vercel[Vercel CDN]
        Supabase2[Supabase]
        HF2[HF Inference]
        OR[OpenRouter]
    end

    React --> FastAPI
    FastAPI --> M1
    FastAPI --> M2
    FastAPI --> M3
    FastAPI --> M4
    React --> Vercel
    FastAPI --> Supabase2
    M1 --> HF2
    M2 --> HF2
    M3 --> OR
```

## Key Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| AI Strategy | Dual-model + fallback | Always works; upgrades with API keys |
| Database | Supabase + SQLite | Cloud-first with zero-config fallback |
| Spike Detection | Composite trigger | Prevents false positives from low traffic |
| Real-time | Supabase Realtime | WebSocket push without custom infra |
| Deployment | Vercel | One-click, global CDN, free tier |
| Background Jobs | APScheduler | In-process, no Redis/Celery needed |
