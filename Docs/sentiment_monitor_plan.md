
# AI-Driven Real-Time Social Sentiment Monitor

## Architecture Overview

```mermaid
graph TB
  subgraph frontend [React Frontend - Vite]
    Dashboard[Sentiment Dashboard]
    TrendChart[Time-Based Trends]
    IncidentView[Incident Panel]
    KeywordConfig[Keyword Config]
  end

  subgraph backend [FastAPI Backend]
    Ingestion[Post Ingestion Service]
    Analyzer[Sentiment Analyzer]
    EmotionClassifier[Emotion Classifier]
    IncidentNarrator[AI Incident Narrator]
    SpikeDetector[Spike Detector]
    KeywordExtractor[Keyword Extractor]
    APIRoutes[REST API Routes]
  end

  subgraph external [External Services]
    HuggingFace[HF Sentiment Model]
    HFEmotion[HF Emotion Model]
    HFTextGen[HF Text Generation]
    MockData[Mock Data Generator]
  end

  subgraph database [Supabase]
    PostsTable[posts table]
    KeywordsTable[keywords table]
    IncidentsTable[incidents table]
    CommentsTable[comments table]
  end

  MockData -->|feeds| Ingestion
  Ingestion -->|stores| PostsTable
  Ingestion -->|triggers| Analyzer
  Analyzer -->|calls| HuggingFace
  Analyzer -->|updates sentiment| PostsTable
  Ingestion -->|triggers| EmotionClassifier
  EmotionClassifier -->|calls| HFEmotion
  EmotionClassifier -->|updates emotion| PostsTable
  SpikeDetector -->|reads| PostsTable
  SpikeDetector -->|creates| IncidentsTable
  SpikeDetector -->|triggers| IncidentNarrator
  IncidentNarrator -->|calls| HFTextGen
  IncidentNarrator -->|writes summary| IncidentsTable
  KeywordExtractor -->|reads| PostsTable
  APIRoutes -->|queries| database
  Dashboard -->|fetches| APIRoutes
  frontend -->|realtime subscription| database
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.13, FastAPI, httpx, APScheduler |
| Frontend | React 18, Vite, Recharts, TailwindCSS, @supabase/supabase-js |
| Database | Supabase (PostgreSQL + Realtime + Row Level Security) |
| AI | Hugging Face Inference API: sentiment (cardiffnlp/twitter-roberta-base-sentiment-latest), emotion (j-hartmann/emotion-english-distilroberta-base), text generation (mistralai/Mistral-7B-Instruct-v0.3) |
| Mock Data | Faker + custom social post templates |

## Project Structure

```
Codeclash-TeamB/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── config.py            # Env vars, Supabase client
│   │   ├── models.py            # Pydantic schemas
│   │   ├── routers/
│   │   │   ├── posts.py         # Post ingestion + listing
│   │   │   ├── keywords.py      # Keyword CRUD
│   │   │   ├── dashboard.py     # Aggregation queries
│   │   │   ├── incidents.py     # Incident management
│   │   │   └── comments.py      # Collaboration comments
│   │   ├── services/
│   │   │   ├── sentiment.py     # HF sentiment classification
│   │   │   ├── emotion.py       # HF 7-class emotion detection
│   │   │   ├── narrator.py      # AI incident summary generator
│   │   │   ├── spike_detector.py # Negative spike logic
│   │   │   ├── keyword_extractor.py # Topic extraction
│   │   │   └── ingestion.py     # Post processing pipeline
│   │   └── mock/
│   │       └── generator.py     # Mock social data generator
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── Dashboard.tsx
│   │   │   ├── SentimentChart.tsx
│   │   │   ├── EmotionHeatmap.tsx
│   │   │   ├── TrendTimeline.tsx
│   │   │   ├── PostFeed.tsx
│   │   │   ├── IncidentPanel.tsx
│   │   │   ├── IncidentNarrative.tsx
│   │   │   ├── KeywordManager.tsx
│   │   │   └── CommentThread.tsx
│   │   ├── hooks/
│   │   │   └── useRealtimePosts.ts
│   │   ├── lib/
│   │   │   └── supabase.ts
│   │   └── types.ts
│   ├── package.json
│   └── .env.example
├── supabase/
│   └── migrations/
│       └── 001_initial_schema.sql
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   └── AI_WORKFLOW.md
└── README.md
```

## Database Schema (Supabase/PostgreSQL)

```mermaid
erDiagram
  keywords {
    uuid id PK
    text keyword
    text brand_name
    boolean is_active
    timestamp created_at
  }

  posts {
    uuid id PK
    text content
    timestamp posted_at
    text source
    text matched_keyword
    text sentiment
    float confidence_score
    text emotion
    float emotion_confidence
    jsonb metadata
    timestamp ingested_at
  }

  incidents {
    uuid id PK
    timestamp detected_at
    text severity
    float severity_score
    text trigger_keyword
    int negative_count
    float spike_rate
    text status
    text ai_summary
    text dominant_emotion
    timestamp resolved_at
  }

  comments {
    uuid id PK
    uuid incident_id FK
    text author_name
    text content
    timestamp created_at
  }

  keywords ||--o{ posts : "matched_keyword"
  incidents ||--o{ comments : "incident_id"
```

## AI Workflow

```mermaid
flowchart LR
  subgraph ingestion [Post Arrives]
    A[Raw Post Text]
  end

  subgraph classification [Dual Classification]
    B[Sentiment Model]
    C[Emotion Model]
  end

  subgraph detection [Spike Detection]
    D["Compare 15min vs 2hr avg"]
    E[Threshold Exceeded?]
  end

  subgraph narrative [AI Narrator]
    F[Cluster Negative Posts]
    G[Generate Summary]
  end

  A --> B
  A --> C
  B -->|"pos/neg/neu + confidence"| D
  C -->|"7 emotions + confidence"| D
  D --> E
  E -->|Yes| F
  F --> G
  G -->|"Human-readable summary"| H[Incident Created]
```

1. **Post ingestion** -- post text arrives via API or mock generator
2. **Keyword matching** -- only posts containing tracked keywords proceed
3. **Dual AI classification** (parallel calls):
   - **Sentiment**: `cardiffnlp/twitter-roberta-base-sentiment-latest` -- 3 classes (positive/neutral/negative) + confidence
   - **Emotion**: `j-hartmann/emotion-english-distilroberta-base` -- 7 classes (anger, disgust, fear, joy, neutral, sadness, surprise) + confidence
4. **Confidence scoring** -- model returns softmax probabilities; highest class becomes label, its probability becomes confidence
5. **Spike detection** (background job every 60s) -- compares negative sentiment rate in last 15min vs trailing 2hr average; if rate exceeds 2x baseline, an incident is created
6. **AI Incident Narrator** (triggered on spike) -- collects the cluster of negative posts from the spike window, constructs a prompt like "Summarize these user complaints into a 2-sentence incident report", sends to HF text-generation (`mistralai/Mistral-7B-Instruct-v0.3`), stores the AI-generated narrative in the incident record
7. **Emotion aggregation** -- the incident also shows the dominant emotion (e.g., "predominantly anger" vs "predominantly fear") to guide response tone
8. **Keyword extraction** -- TF-IDF on negative posts within incident window to surface trending terms

### Why This AI Architecture is Novel

- **Emotion adds actionable context**: "Negative" tells you there's a problem; "anger" tells you customers are frustrated (respond fast), "fear" tells you there's a security/trust concern (escalate to engineering)
- **AI Narrator saves hours**: Instead of reading 50+ posts, the team gets a 2-sentence summary like: "Users on Android are reporting crashes when applying discount codes at checkout. Most complaints mention error code 5012 after the latest app update."
- **Dual model pipeline shows sophisticated AI usage**: Not just one API call -- the system orchestrates multiple AI models for different purposes, combining their outputs into a unified insight

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/posts/ingest` | Ingest a batch of posts |
| GET | `/api/posts` | List posts (filterable by keyword, sentiment, time) |
| GET | `/api/dashboard/summary` | Total mentions, sentiment breakdown |
| GET | `/api/dashboard/trends` | Time-series sentiment data |
| GET | `/api/keywords` | List tracked keywords |
| POST | `/api/keywords` | Add a keyword |
| DELETE | `/api/keywords/{id}` | Remove a keyword |
| GET | `/api/incidents` | List detected incidents |
| GET | `/api/incidents/{id}` | Incident detail with sample posts |
| POST | `/api/incidents/{id}/comments` | Add comment to incident |
| POST | `/api/mock/generate` | Trigger mock data generation |

## Key Implementation Details

- **Realtime**: Supabase Realtime subscriptions on `posts` and `incidents` tables push new data to the React frontend via WebSocket -- no polling needed
- **Spike Detection**: APScheduler runs a background task every 60 seconds that queries the last 15 min of posts, calculates negative ratio, and compares against the 2-hour rolling average
- **Mock Data**: The generator creates realistic posts using templates for various sentiment scenarios (product complaints, praise, neutral mentions) with configurable volume bursts to simulate spikes
- **HF Model Choice**: `cardiffnlp/twitter-roberta-base-sentiment-latest` is specifically trained on social media text and handles slang, hashtags, and informal language well
- **Emotion Heatmap**: Frontend displays a radial/heatmap chart showing the distribution of all 7 emotions over time -- visually striking and instantly communicates the "mood" of the audience
- **AI Summary Card**: Each incident shows the narrator-generated summary at the top, so team members can triage without reading individual posts

## Features Delivered

**Basic (all 5):**
1. Social Post Ingestion (mock + API)
2. AI-Based Sentiment Analysis (HF Inference API)
3. Keyword/Brand Tracking (CRUD + filtering)
4. Sentiment Dashboard (charts + post feed)
5. Time-Based Sentiment Trends (hourly aggregation)

**Advanced (3 of 3 -- all delivered):**
1. Negative Sentiment Spike Detection (moving average comparison)
2. Keyword/Topic Extraction (trending terms in incidents)
3. Incident Severity Scoring (volume + speed + keyword importance)

**Collaboration (2 of 2 -- all delivered):**
1. Shared Incident View (with AI-generated summary + dominant emotion)
2. Comments and Action Notes (team annotations on incidents)

**Novel Differentiators (bonus):**
1. AI Incident Narrator -- LLM-generated 2-sentence incident summaries
2. 7-Class Emotion Detection -- anger/fear/disgust/sadness/joy/surprise/neutral with heatmap visualization
3. Emotion-Guided Response Priority -- anger = respond fast, fear = escalate to security

## Build Order

Implementation will proceed in this sequence to allow incremental testing:
1. Supabase schema + backend scaffolding
2. Sentiment + emotion analysis services (dual HF integration)
3. Post ingestion pipeline + mock data generator
4. Dashboard API endpoints
5. Spike detection background job + AI incident narrator
6. React frontend (dashboard, emotion heatmap, charts, post feed)
7. Incident management + collaboration features
8. Keyword extraction
9. Documentation (architecture, API docs, AI workflow)
