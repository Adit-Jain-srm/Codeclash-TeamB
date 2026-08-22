# 3. API Design

## Base URL
- Development: `http://localhost:8000`
- Production: Vercel serverless / Railway

## Endpoints (15 total)

### Ingestion & Analysis

| Method | Endpoint | Responsibility |
|--------|----------|---------------|
| `POST` | `/api/ingest` | Batch ingest posts → AI classification → store |
| `POST` | `/api/ingest/mock` | Generate story-driven mock crisis data |
| `POST` | `/api/analyze` | Ad-hoc text analysis (explainable, with tokens) |

### Dashboard & Visualization

| Method | Endpoint | Responsibility |
|--------|----------|---------------|
| `GET` | `/api/dashboard` | KPIs: total mentions, sentiment breakdown, emotion breakdown, topics, open incidents |
| `GET` | `/api/dashboard/emotions` | Emotion distribution over time (for heatmap) |
| `GET` | `/api/trends?bucket_minutes=60` | Time-bucketed sentiment series + detected spikes |
| `GET` | `/api/posts?limit=50&sentiment=negative` | Paginated posts with filters |

### Keyword/Brand Tracking

| Method | Endpoint | Responsibility |
|--------|----------|---------------|
| `GET` | `/api/keywords` | List all tracked keywords |
| `POST` | `/api/keywords` | Add a keyword to track |
| `DELETE` | `/api/keywords/{term}` | Stop tracking a keyword |

### Incident Management & Collaboration

| Method | Endpoint | Responsibility |
|--------|----------|---------------|
| `GET` | `/api/incidents` | All incidents ranked by severity (with AI summary + comments) |
| `POST` | `/api/detect` | Manually trigger spike detection + AI narrator |
| `POST` | `/api/incidents/{id}/comments` | Add team comment or action note |
| `POST` | `/api/incidents/{id}/status` | Update status (open/investigating/resolved/dismissed) |

### System

| Method | Endpoint | Responsibility |
|--------|----------|---------------|
| `GET` | `/api/health` | Health check + active AI engine status |
| `POST` | `/api/reset` | Wipe all data (demo convenience) |

## Example Request/Response

### Analyze Text (most impressive for demo)
```
POST /api/analyze
Body: { "text": "The app is completely DOWN! Total outage 😡" }

Response:
{
  "label": "negative",
  "confidence": 0.953,
  "emotion": "anger",
  "emotion_confidence": 0.847,
  "compound": -0.8402,
  "explanation": [
    {"token": "DOWN", "weight": -1.8},
    {"token": "outage", "weight": -3.2}
  ],
  "model": "hf-roberta"
}
```

### Dashboard Summary
```
GET /api/dashboard

Response:
{
  "total_mentions": 142,
  "sentiment_breakdown": {"positive": 45, "neutral": 32, "negative": 65},
  "negative_ratio": 0.458,
  "emotion_breakdown": {"anger": 28, "fear": 12, "sadness": 8, "joy": 35, ...},
  "trending_negative_topics": [{"term": "outage", "score": 4.2}, ...],
  "open_incidents": 2
}
```
