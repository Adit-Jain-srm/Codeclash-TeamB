"""
PulseGuard - Social Sentiment Monitor API
==========================================

FastAPI backend that ingests posts, runs AI sentiment + emotion analysis,
detects negative-sentiment spikes, scores incident severity, generates AI
incident narratives, and supports team collaboration.

Run:
    uvicorn main:app --reload --port 8000

API overview:
    POST   /api/ingest              Ingest posts (list) -> AI-scored & stored
    POST   /api/ingest/mock         Generate + ingest a story-driven mock stream
    GET    /api/keywords            List tracked keywords
    POST   /api/keywords            Add a tracked keyword
    DELETE /api/keywords/{term}     Remove a tracked keyword
    GET    /api/posts               Recent posts (filterable by sentiment)
    GET    /api/dashboard           Aggregated stats for the dashboard
    GET    /api/dashboard/emotions  Emotion distribution over time
    GET    /api/trends              Time-bucketed sentiment trend series
    POST   /api/analyze             Ad-hoc: analyse arbitrary text (explainable)
    POST   /api/detect              Run spike detection -> create/refresh incidents
    GET    /api/incidents           Ranked incidents (with topics + comments)
    POST   /api/incidents/{id}/comments   Add a comment / action note
    POST   /api/incidents/{id}/status     Update incident status
    POST   /api/reset               Wipe all data (demo convenience)
    GET    /api/health              Health check
"""

from __future__ import annotations

import logging
import os
import sys
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Ensure the backend directory is on sys.path for module resolution
sys.path.insert(0, os.path.dirname(__file__))

import db
import mock_data
from ai_engine import analyze as ai_analyze, analyze_async, analyze_batch_async
from analytics import bucket_series, detect_spikes, extract_topics, severity_score

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# APScheduler for background spike detection
_scheduler = None


def _start_scheduler():
    """Start APScheduler for periodic spike detection. Skipped on serverless."""
    global _scheduler
    if os.environ.get("VERCEL"):
        logger.info("Running on Vercel serverless, skipping background scheduler")
        return
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        _scheduler = AsyncIOScheduler()
        _scheduler.add_job(_scheduled_detection, "interval", seconds=60, id="spike_detection")
        _scheduler.start()
        logger.info("Background scheduler started (spike detection every 60s)")
    except ImportError:
        logger.warning("APScheduler not installed, background detection disabled")
    except Exception as e:
        logger.error(f"Failed to start scheduler: {e}")


async def _scheduled_detection():
    """Background task: run spike detection and generate AI summaries for new incidents."""
    try:
        result = await _run_detection_async()
        if result["incidents"]:
            logger.info(f"Scheduled detection found {len(result['incidents'])} incidents")
    except Exception as e:
        logger.error(f"Scheduled detection failed: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    _start_scheduler()
    yield
    if _scheduler:
        _scheduler.shutdown(wait=False)


app = FastAPI(title="PulseGuard - AI Social Sentiment Monitor", version="2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------- request models -------------------------------
class RawPost(BaseModel):
    text: str
    source: str = "Unknown"
    timestamp: Optional[str] = None
    external_id: Optional[str] = None
    matched_keyword: Optional[str] = None


class KeywordIn(BaseModel):
    term: str


class AnalyzeIn(BaseModel):
    text: str


class CommentIn(BaseModel):
    author: str
    body: str
    kind: str = "comment"


class StatusIn(BaseModel):
    status: str


class MockIn(BaseModel):
    brand: str = "nimbuspay"
    hours: int = 6
    fresh: bool = True  # start a clean single-brand scenario (recommended for demos)


# ------------------------------ helpers -----------------------------------
def _matches_keywords(text: str, keywords: List[str]) -> Optional[str]:
    low = text.lower()
    for k in keywords:
        if k in low:
            return k
    return None


def _ingest_one_sync(raw: dict, keywords: List[str], enforce_keywords: bool) -> Optional[int]:
    """Synchronous ingest using VADER (for mock data bulk loading)."""
    text = raw["text"]
    matched = raw.get("matched_keyword") or _matches_keywords(text, keywords)
    if enforce_keywords and keywords and not matched:
        return None

    result = ai_analyze(text)
    post = {
        "external_id": raw.get("external_id"),
        "text": text,
        "source": raw.get("source", "Unknown"),
        "timestamp": raw.get("timestamp") or datetime.now().isoformat(),
        "matched_keyword": matched,
        "sentiment": result["label"],
        "confidence": result["confidence"],
        "compound": result["compound"],
        "emotion": result.get("emotion", "neutral"),
        "emotion_confidence": result.get("emotion_confidence", 0.0),
        "explanation": result["explanation"],
    }
    return db.insert_post(post)


async def _ingest_one_async(raw: dict, keywords: List[str], enforce_keywords: bool) -> Optional[int]:
    """Async ingest using HF API with VADER fallback."""
    text = raw["text"]
    matched = raw.get("matched_keyword") or _matches_keywords(text, keywords)
    if enforce_keywords and keywords and not matched:
        return None

    result = await analyze_async(text)
    post = {
        "external_id": raw.get("external_id"),
        "text": text,
        "source": raw.get("source", "Unknown"),
        "timestamp": raw.get("timestamp") or datetime.now().isoformat(),
        "matched_keyword": matched,
        "sentiment": result["label"],
        "confidence": result["confidence"],
        "compound": result["compound"],
        "emotion": result.get("emotion", "neutral"),
        "emotion_confidence": result.get("emotion_confidence", 0.0),
        "explanation": result["explanation"],
    }
    return db.insert_post(post)


async def _run_detection_async(bucket_minutes: int = 30) -> dict:
    """Detect spikes, generate AI summaries, and materialise as ranked incidents."""
    from app.narrator import generate_incident_summary

    analytics_posts = db.get_all_posts_for_analytics()
    series = bucket_series(analytics_posts, bucket_minutes)
    spikes = detect_spikes(series)

    created = []
    for spike in spikes:
        bucket_start = datetime.fromisoformat(spike["time"])
        bucket_posts = [
            p
            for p in analytics_posts
            if p["sentiment"] == "negative"
            and 0 <= (p["timestamp"] - bucket_start).total_seconds() < bucket_minutes * 60
        ]
        texts = [p["text"] for p in bucket_posts]
        topics = extract_topics(texts, top_n=6, exclude=set(db.get_keywords()))
        sev = severity_score(
            neg_volume=spike["negative"],
            rate_of_change=spike["rate_of_change"],
            topics=topics,
            texts=texts,
            total_volume=next(
                (b["total"] for b in series if b["time"] == spike["time"]), spike["negative"]
            ),
        )

        # Compute dominant emotion from bucket posts
        emotion_counts: Counter = Counter()
        for p in bucket_posts:
            emotion_counts[p.get("emotion", "neutral")] += 1
        dominant_emotion = emotion_counts.most_common(1)[0][0] if emotion_counts else "neutral"

        # Generate AI incident summary
        ai_summary = None
        if texts:
            try:
                ai_summary = await generate_incident_summary(texts, dict(emotion_counts))
            except Exception as e:
                logger.error(f"Narrator failed: {e}")

        inc = {
            "time_bucket": spike["time"],
            "severity_score": sev["score"],
            "priority": sev["priority"],
            "neg_volume": spike["negative"],
            "total_volume": sev["total_volume"],
            "factors": sev["factors"],
            "topics": topics,
            "sample_posts": texts[:4],
            "ai_summary": ai_summary,
            "dominant_emotion": dominant_emotion,
        }
        iid = db.upsert_incident(inc)
        inc["id"] = iid
        created.append(inc)

    return {"incidents": created}


# ------------------------------ endpoints ---------------------------------

@app.get("/api/health")
async def health_check():
    """Health check endpoint with service status."""
    from app.config import get_settings
    settings = get_settings()

    return {
        "status": "healthy",
        "version": "2.0",
        "services": {
            "database": "supabase" if db._use_supabase() else "sqlite",
            "sentiment_engine": "hf-roberta" if settings.has_hf else "vader",
            "emotion_engine": "hf-distilroberta" if settings.has_hf else "disabled",
            "narrator": "openrouter" if settings.has_openrouter else "template",
        },
        "post_count": db.count_posts(),
    }


@app.post("/api/analyze")
async def analyze_text(payload: AnalyzeIn):
    """Explainable ad-hoc sentiment + emotion analysis."""
    result = await analyze_async(payload.text)
    return result


@app.post("/api/ingest")
async def ingest(posts: List[RawPost]):
    """Ingest posts with async HF API analysis."""
    keywords = db.get_keywords()
    ingested, skipped = 0, 0

    # Batch analyze all texts first for efficiency
    texts_to_analyze = []
    raw_posts_data = []
    for p in posts:
        raw = p.model_dump()
        text = raw["text"]
        matched = raw.get("matched_keyword") or _matches_keywords(text, keywords)
        if keywords and not matched:
            skipped += 1
            continue
        raw["matched_keyword"] = matched
        texts_to_analyze.append(text)
        raw_posts_data.append(raw)

    if texts_to_analyze:
        results = await analyze_batch_async(texts_to_analyze)
        for raw, result in zip(raw_posts_data, results):
            post = {
                "external_id": raw.get("external_id"),
                "text": raw["text"],
                "source": raw.get("source", "Unknown"),
                "timestamp": raw.get("timestamp") or datetime.now().isoformat(),
                "matched_keyword": raw.get("matched_keyword"),
                "sentiment": result["label"],
                "confidence": result["confidence"],
                "compound": result["compound"],
                "emotion": result.get("emotion", "neutral"),
                "emotion_confidence": result.get("emotion_confidence", 0.0),
                "explanation": result["explanation"],
            }
            pid = db.insert_post(post)
            if pid:
                ingested += 1

    return {"ingested": ingested, "skipped_no_keyword": skipped}


@app.post("/api/ingest/mock")
async def ingest_mock(payload: MockIn):
    """Generate a realistic mock stream and ingest it end-to-end.

    By default this runs a CLEAN, single-brand scenario: it wipes prior data
    and makes the requested brand the only tracked keyword.
    """
    brand = payload.brand.strip().lower()
    if payload.fresh:
        db.reset_all()
        for k in db.get_keywords():
            db.remove_keyword(k)
    db.add_keyword(brand)
    keywords = db.get_keywords()
    raw = mock_data.generate(brand=brand, hours=payload.hours)
    ingested = 0
    for r in raw:
        if _ingest_one_sync(r, keywords, enforce_keywords=False):
            ingested += 1
    # Auto-run detection so incidents appear immediately.
    detection = await _run_detection_async()
    return {
        "brand": brand,
        "ingested": ingested,
        "incidents_detected": len(detection["incidents"]),
    }


@app.get("/api/keywords")
def list_keywords():
    return {"keywords": db.get_keywords()}


@app.post("/api/keywords")
def add_keyword(payload: KeywordIn):
    db.add_keyword(payload.term)
    return {"keywords": db.get_keywords()}


@app.delete("/api/keywords/{term}")
def delete_keyword(term: str):
    db.remove_keyword(term)
    return {"keywords": db.get_keywords()}


@app.get("/api/posts")
def posts(limit: int = 50, sentiment: Optional[str] = None):
    return {"posts": db.get_posts(limit=limit, sentiment=sentiment)}


@app.get("/api/dashboard")
def dashboard():
    all_posts = db.get_posts()
    total = len(all_posts)
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    for p in all_posts:
        counts[p["sentiment"]] += 1
    neg_ratio = round(counts["negative"] / total, 3) if total else 0.0

    neg_texts = [p["text"] for p in all_posts if p["sentiment"] == "negative"]
    topics = extract_topics(neg_texts, top_n=8, exclude=set(db.get_keywords()))

    # Emotion breakdown
    emotion_counts: Counter = Counter()
    for p in all_posts:
        emotion_counts[p.get("emotion", "neutral")] += 1

    return {
        "total_mentions": total,
        "sentiment_breakdown": counts,
        "negative_ratio": neg_ratio,
        "trending_negative_topics": topics,
        "emotion_breakdown": dict(emotion_counts),
        "open_incidents": sum(1 for i in db.get_incidents() if i["status"] == "open"),
        "recent_posts": db.get_posts(limit=10),
    }


@app.get("/api/dashboard/emotions")
def dashboard_emotions(limit: int = 500):
    """Emotion distribution over time for the emotions dashboard."""
    posts_data = db.get_posts_with_emotions(limit=limit)

    # Aggregate by emotion
    emotion_totals: Counter = Counter()
    for p in posts_data:
        emotion_totals[p["emotion"]] += 1

    # Time series: bucket emotions by hour
    hourly_emotions: dict = {}
    for p in posts_data:
        ts = p["timestamp"]
        if isinstance(ts, str):
            try:
                hour_key = ts[:13] + ":00:00"
            except (IndexError, TypeError):
                continue
        else:
            hour_key = ts.strftime("%Y-%m-%dT%H:00:00")

        if hour_key not in hourly_emotions:
            hourly_emotions[hour_key] = Counter()
        hourly_emotions[hour_key][p["emotion"]] += 1

    time_series = [
        {"time": k, "emotions": dict(v)}
        for k, v in sorted(hourly_emotions.items())
    ]

    return {
        "total_posts_analyzed": len(posts_data),
        "emotion_distribution": dict(emotion_totals),
        "time_series": time_series,
    }


@app.get("/api/trends")
def trends(bucket_minutes: int = 30):
    series = bucket_series(db.get_all_posts_for_analytics(), bucket_minutes)
    spikes = detect_spikes(series)
    return {"series": series, "spikes": spikes, "bucket_minutes": bucket_minutes}


@app.post("/api/detect")
async def detect(bucket_minutes: int = 30):
    return await _run_detection_async(bucket_minutes)


@app.get("/api/incidents")
def incidents():
    return {"incidents": db.get_incidents()}


@app.post("/api/incidents/{incident_id}/comments")
def add_incident_comment(incident_id: str, payload: CommentIn):
    comment = db.add_comment(incident_id, payload.author, payload.body, payload.kind)
    return comment


@app.post("/api/incidents/{incident_id}/status")
def update_status(incident_id: str, payload: StatusIn):
    db.set_incident_status(incident_id, payload.status)
    return {"ok": True, "status": payload.status}


@app.post("/api/reset")
def reset():
    db.reset_all()
    return {"ok": True}


# ------------------------- serve the frontend -----------------------------
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
