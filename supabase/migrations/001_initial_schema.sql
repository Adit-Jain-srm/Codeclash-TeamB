-- PulseGuard: AI-Driven Social Sentiment Monitor
-- Initial schema for Supabase (PostgreSQL)

create extension if not exists "uuid-ossp";

-- Keywords/brands being tracked
create table keywords (
  id uuid primary key default uuid_generate_v4(),
  term text not null unique,
  brand_name text,
  is_active boolean default true,
  created_at timestamptz default now()
);

-- Social media posts with AI-scored sentiment and emotion
create table posts (
  id uuid primary key default uuid_generate_v4(),
  external_id text,
  content text not null,
  source text not null default 'Unknown',
  posted_at timestamptz not null default now(),
  matched_keyword text,
  sentiment text not null check (sentiment in ('positive', 'neutral', 'negative')),
  confidence float,
  emotion text check (emotion in ('anger', 'disgust', 'fear', 'joy', 'neutral', 'sadness', 'surprise')),
  emotion_confidence float,
  compound float,
  explanation jsonb default '[]'::jsonb,
  ingested_at timestamptz default now()
);

-- Detected negative-sentiment spike incidents
create table incidents (
  id uuid primary key default uuid_generate_v4(),
  created_at timestamptz default now(),
  time_bucket timestamptz not null,
  severity_score float not null default 0,
  priority text not null default 'P4 - Low',
  neg_volume integer not null default 0,
  total_volume integer not null default 0,
  factors jsonb default '{}'::jsonb,
  topics jsonb default '[]'::jsonb,
  sample_posts jsonb default '[]'::jsonb,
  ai_summary text,
  dominant_emotion text,
  status text default 'open' check (status in ('open', 'investigating', 'resolved', 'dismissed'))
);

-- Collaboration: comments and action notes on incidents
create table comments (
  id uuid primary key default uuid_generate_v4(),
  incident_id uuid not null references incidents(id) on delete cascade,
  author text not null,
  body text not null,
  kind text default 'comment' check (kind in ('comment', 'action_note')),
  created_at timestamptz default now()
);

-- Indexes for query performance
create index idx_posts_posted_at on posts(posted_at desc);
create index idx_posts_sentiment on posts(sentiment);
create index idx_posts_emotion on posts(emotion);
create index idx_posts_matched_keyword on posts(matched_keyword);
create index idx_incidents_severity on incidents(severity_score desc);
create index idx_incidents_status on incidents(status);
create index idx_comments_incident on comments(incident_id);

-- Enable Supabase Realtime for live dashboard updates
alter publication supabase_realtime add table posts;
alter publication supabase_realtime add table incidents;
alter publication supabase_realtime add table comments;

-- Row Level Security (permissive for hackathon demo)
alter table keywords enable row level security;
alter table posts enable row level security;
alter table incidents enable row level security;
alter table comments enable row level security;

create policy "Allow all on keywords" on keywords for all using (true) with check (true);
create policy "Allow all on posts" on posts for all using (true) with check (true);
create policy "Allow all on incidents" on incidents for all using (true) with check (true);
create policy "Allow all on comments" on comments for all using (true) with check (true);
