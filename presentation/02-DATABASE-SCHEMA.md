# 2. Database Schema

## ER Diagram

```mermaid
erDiagram
    keywords {
        uuid id PK
        text term UK "e.g. 'nimbuspay'"
        text brand_name "human-readable name"
        boolean is_active "toggle tracking"
        timestamptz created_at
    }

    posts {
        uuid id PK
        text external_id "source platform ID"
        text content "post text"
        text source "Twitter, Reddit, etc."
        timestamptz posted_at "when posted"
        text matched_keyword FK "which keyword matched"
        text sentiment "positive/neutral/negative"
        float confidence "0.0 - 1.0"
        text emotion "7 Ekman classes"
        float emotion_confidence "0.0 - 1.0"
        float compound "VADER compound score"
        jsonb explanation "token contributions"
        timestamptz ingested_at "when we processed it"
    }

    incidents {
        uuid id PK
        timestamptz created_at
        timestamptz time_bucket "which time window"
        float severity_score "0-100"
        text priority "P1 Critical to P4 Low"
        integer neg_volume "negative post count"
        integer total_volume "total posts in window"
        jsonb factors "volume/velocity/keyword scores"
        jsonb topics "TF-IDF extracted terms"
        jsonb sample_posts "evidence posts"
        text ai_summary "LLM-generated 2-sentence summary"
        text dominant_emotion "most common emotion"
        text status "open/investigating/resolved/dismissed"
    }

    comments {
        uuid id PK
        uuid incident_id FK
        text author "team member name"
        text body "comment content"
        text kind "comment or action_note"
        timestamptz created_at
    }

    keywords ||--o{ posts : "filters incoming posts"
    incidents ||--o{ comments : "team collaboration"
```

## Table Definitions (SQL)

```sql
-- Keywords/brands being tracked
CREATE TABLE keywords (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  term TEXT NOT NULL UNIQUE,
  brand_name TEXT,
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMPTZ DEFAULT now()
);

-- Social media posts with dual AI classification
CREATE TABLE posts (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  external_id TEXT,
  content TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT 'Unknown',
  posted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  matched_keyword TEXT,
  sentiment TEXT NOT NULL CHECK (sentiment IN ('positive', 'neutral', 'negative')),
  confidence FLOAT,
  emotion TEXT CHECK (emotion IN ('anger','disgust','fear','joy','neutral','sadness','surprise')),
  emotion_confidence FLOAT,
  compound FLOAT,
  explanation JSONB DEFAULT '[]'::jsonb,
  ingested_at TIMESTAMPTZ DEFAULT now()
);

-- Detected incidents with AI summaries
CREATE TABLE incidents (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  created_at TIMESTAMPTZ DEFAULT now(),
  time_bucket TIMESTAMPTZ NOT NULL,
  severity_score FLOAT NOT NULL DEFAULT 0,
  priority TEXT NOT NULL DEFAULT 'P4 - Low',
  neg_volume INTEGER NOT NULL DEFAULT 0,
  total_volume INTEGER NOT NULL DEFAULT 0,
  factors JSONB DEFAULT '{}'::jsonb,
  topics JSONB DEFAULT '[]'::jsonb,
  sample_posts JSONB DEFAULT '[]'::jsonb,
  ai_summary TEXT,
  dominant_emotion TEXT,
  status TEXT DEFAULT 'open'
);

-- Team collaboration on incidents
CREATE TABLE comments (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  incident_id UUID NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
  author TEXT NOT NULL,
  body TEXT NOT NULL,
  kind TEXT DEFAULT 'comment',
  created_at TIMESTAMPTZ DEFAULT now()
);
```

## Indexes (Performance)

```sql
CREATE INDEX idx_posts_posted_at ON posts(posted_at DESC);
CREATE INDEX idx_posts_sentiment ON posts(sentiment);
CREATE INDEX idx_posts_emotion ON posts(emotion);
CREATE INDEX idx_incidents_severity ON incidents(severity_score DESC);
CREATE INDEX idx_comments_incident ON comments(incident_id);
```

## Relationships

- `keywords` → configures which `posts` get processed (keyword filter)
- `incidents` → has many `comments` (team collaboration)
- `posts` are linked to `keywords` via `matched_keyword` field
- `incidents` reference time windows of `posts` (sample_posts stored as evidence)
