# PulseGuard API Documentation

## Base URL

Development: `http://localhost:8000`
Production: `https://pulseguard-api.vercel.app`

## Endpoints

### Health & Status

#### `GET /api/health`
Returns service status and configured AI engines.

**Response:**
```json
{
  "status": "healthy",
  "version": "2.0",
  "services": {
    "database": "sqlite",
    "sentiment_engine": "hf-roberta",
    "emotion_engine": "hf-distilroberta",
    "narrator": "openrouter"
  },
  "post_count": 142
}
```

---

### Post Ingestion

#### `POST /api/ingest`
Ingest a batch of social media posts. Posts are filtered by tracked keywords and analyzed by the AI engine.

**Request Body:**
```json
[
  {
    "text": "The app is broken again!",
    "source": "Twitter",
    "timestamp": "2026-08-22T14:30:00",
    "external_id": "tweet-12345",
    "matched_keyword": "nimbuspay"
  }
]
```

**Response:**
```json
{ "ingested": 8, "skipped_no_keyword": 2 }
```

#### `POST /api/ingest/mock`
Generate realistic story-driven mock data (calm → crisis → recovery).

**Request Body:**
```json
{ "brand": "nimbuspay", "hours": 6 }
```

**Response:**
```json
{ "ingested": 65, "incidents_detected": 2 }
```

---

### Sentiment Analysis

#### `POST /api/analyze`
Ad-hoc explainable analysis of any text.

**Request Body:**
```json
{ "text": "This app is completely DOWN! Total outage, can't log in." }
```

**Response:**
```json
{
  "label": "negative",
  "confidence": 0.953,
  "compound": -0.8402,
  "emotion": "anger",
  "emotion_confidence": 0.847,
  "explanation": [
    { "token": "DOWN", "weight": -1.8 },
    { "token": "outage", "weight": -3.2 }
  ],
  "model": "hf-roberta"
}
```

---

### Keywords / Brand Tracking

#### `GET /api/keywords`
List all tracked keywords.

#### `POST /api/keywords`
Add a keyword. Body: `{ "term": "mybrand" }`

#### `DELETE /api/keywords/{term}`
Remove a keyword.

---

### Dashboard & Trends

#### `GET /api/dashboard`
Aggregated stats: total mentions, sentiment breakdown, emotion breakdown, trending topics, open incidents.

#### `GET /api/dashboard/emotions`
Emotion distribution over time (hourly buckets) for the emotion heatmap.

#### `GET /api/trends?bucket_minutes=60`
Time-bucketed sentiment series with detected spikes.

---

### Incidents & Collaboration

#### `GET /api/incidents`
All detected incidents, ranked by severity score, with AI summaries and comments.

#### `POST /api/detect`
Manually trigger spike detection + AI narrator.

#### `POST /api/incidents/{id}/comments`
Add a team comment or action note to an incident.

**Request Body:**
```json
{ "author": "Jane", "body": "Engineering team investigating", "kind": "action_note" }
```

#### `POST /api/incidents/{id}/status`
Update incident status. Body: `{ "status": "investigating" }`

Valid statuses: `open`, `investigating`, `resolved`, `dismissed`

---

### Admin

#### `POST /api/reset`
Wipe all data (demo convenience).

#### `GET /api/posts?limit=50&sentiment=negative`
List posts with optional filters.
