"""
Persistence layer with Supabase PRIMARY and SQLite FALLBACK.

If SUPABASE_URL is configured, all operations go through Supabase.
Otherwise, the existing SQLite implementation is used, ensuring the
demo works without any cloud dependencies.

Schema (Supabase tables):
  keywords  (id uuid, term text, brand_name text, is_active bool, created_at timestamptz)
  posts     (id uuid, external_id text, content text, source text, posted_at timestamptz,
             matched_keyword text, sentiment text, confidence float, emotion text,
             emotion_confidence float, compound float, explanation jsonb, ingested_at timestamptz)
  incidents (id uuid, created_at timestamptz, time_bucket timestamptz, severity_score float,
             priority text, neg_volume int, total_volume int, factors jsonb, topics jsonb,
             sample_posts jsonb, ai_summary text, dominant_emotion text, status text default 'open')
  comments  (id uuid, incident_id uuid references incidents, author text, body text,
             kind text, created_at timestamptz)
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
from datetime import datetime, timezone
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# Use /tmp on serverless (Vercel), local dir otherwise
if os.environ.get("VERCEL"):
    DB_PATH = "/tmp/sentiment.db"
else:
    DB_PATH = os.path.join(os.path.dirname(__file__), "sentiment.db")


def _use_supabase() -> bool:
    """Check if Supabase should be used."""
    try:
        from app.config import get_supabase
        return get_supabase() is not None
    except Exception:
        return False


def _get_sb():
    """Get the Supabase client (assumes _use_supabase() returned True)."""
    from app.config import get_supabase
    return get_supabase()


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


# ===========================================================================
# SQLite implementation (fallback)
# ===========================================================================

_db_initialized = False

def _get_conn() -> sqlite3.Connection:
    global _db_initialized
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if not _db_initialized:
        _init_sqlite_tables(conn)
        _db_initialized = True
    return conn


def _init_sqlite_tables(conn) -> None:
    """Create tables if they don't exist (called lazily on first connection)."""
    c = conn.cursor()
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS keywords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            term TEXT UNIQUE NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id TEXT,
            text TEXT NOT NULL,
            source TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            matched_keyword TEXT,
            sentiment TEXT NOT NULL,
            confidence REAL,
            compound REAL,
            emotion TEXT DEFAULT 'neutral',
            emotion_confidence REAL DEFAULT 0.0,
            explanation TEXT
        );

        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            time_bucket TEXT NOT NULL,
            severity_score REAL NOT NULL,
            priority TEXT NOT NULL,
            neg_volume INTEGER NOT NULL,
            total_volume INTEGER NOT NULL,
            factors TEXT,
            topics TEXT,
            sample_posts TEXT,
            ai_summary TEXT,
            dominant_emotion TEXT,
            status TEXT DEFAULT 'open'
        );

        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_id INTEGER NOT NULL,
            author TEXT NOT NULL,
            body TEXT NOT NULL,
            kind TEXT DEFAULT 'comment',
            created_at TEXT NOT NULL,
            FOREIGN KEY (incident_id) REFERENCES incidents(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_posts_ts ON posts(timestamp);
        CREATE INDEX IF NOT EXISTS idx_posts_sent ON posts(sentiment);
        """
    )
    conn.commit()


# ===========================================================================
# Unified API (delegates to Supabase or SQLite)
# ===========================================================================

def init_db() -> None:
    """Initialize the database. On serverless, this is lazy via _get_conn."""
    if _use_supabase():
        logger.info("Using Supabase as persistence layer")
    else:
        logger.info("Using SQLite as persistence layer (fallback mode)")
        conn = _get_conn()
        conn.close()


# ----------------------------- keywords -----------------------------------

def add_keyword(term: str) -> None:
    term = term.lower().strip()
    if _use_supabase():
        sb = _get_sb()
        existing = sb.table("keywords").select("id").eq("term", term).execute()
        if not existing.data:
            sb.table("keywords").insert({
                "term": term,
                "brand_name": term,
                "is_active": True,
                "created_at": _utcnow(),
            }).execute()
    else:
        conn = _get_conn()
        try:
            conn.execute(
                "INSERT OR IGNORE INTO keywords(term, created_at) VALUES (?, ?)",
                (term, _utcnow()),
            )
            conn.commit()
        finally:
            conn.close()


def remove_keyword(term: str) -> None:
    term = term.lower().strip()
    if _use_supabase():
        sb = _get_sb()
        sb.table("keywords").delete().eq("term", term).execute()
    else:
        conn = _get_conn()
        conn.execute("DELETE FROM keywords WHERE term = ?", (term,))
        conn.commit()
        conn.close()


def get_keywords() -> List[str]:
    if _use_supabase():
        sb = _get_sb()
        result = sb.table("keywords").select("term").eq("is_active", True).order("term").execute()
        return [r["term"] for r in result.data]
    else:
        conn = _get_conn()
        rows = conn.execute("SELECT term FROM keywords ORDER BY term").fetchall()
        conn.close()
        return [r["term"] for r in rows]


# ------------------------------- posts ------------------------------------

def insert_post(post: Dict) -> int:
    if _use_supabase():
        sb = _get_sb()
        data = {
            "external_id": post.get("external_id"),
            "content": post["text"],
            "source": post["source"],
            "posted_at": post["timestamp"],
            "matched_keyword": post.get("matched_keyword"),
            "sentiment": post["sentiment"],
            "confidence": post.get("confidence"),
            "compound": post.get("compound"),
            "emotion": post.get("emotion", "neutral"),
            "emotion_confidence": post.get("emotion_confidence", 0.0),
            "explanation": post.get("explanation", []),
            "ingested_at": _utcnow(),
        }
        result = sb.table("posts").insert(data).execute()
        return result.data[0]["id"] if result.data else 0
    else:
        conn = _get_conn()
        cur = conn.execute(
            """INSERT INTO posts
               (external_id, text, source, timestamp, matched_keyword,
                sentiment, confidence, compound, emotion, emotion_confidence, explanation)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                post.get("external_id"),
                post["text"],
                post["source"],
                post["timestamp"],
                post.get("matched_keyword"),
                post["sentiment"],
                post.get("confidence"),
                post.get("compound"),
                post.get("emotion", "neutral"),
                post.get("emotion_confidence", 0.0),
                json.dumps(post.get("explanation", [])),
            ),
        )
        conn.commit()
        pid = cur.lastrowid
        conn.close()
        return pid


def get_posts(limit: Optional[int] = None, sentiment: Optional[str] = None) -> List[Dict]:
    if _use_supabase():
        sb = _get_sb()
        query = sb.table("posts").select("*")
        if sentiment:
            query = query.eq("sentiment", sentiment)
        query = query.order("posted_at", desc=True)
        if limit:
            query = query.limit(limit)
        result = query.execute()
        out = []
        for r in result.data:
            out.append({
                "id": r["id"],
                "external_id": r.get("external_id"),
                "text": r.get("content", ""),
                "source": r.get("source", "Unknown"),
                "timestamp": r.get("posted_at", ""),
                "matched_keyword": r.get("matched_keyword"),
                "sentiment": r["sentiment"],
                "confidence": r.get("confidence"),
                "compound": r.get("compound"),
                "emotion": r.get("emotion", "neutral"),
                "emotion_confidence": r.get("emotion_confidence", 0.0),
                "explanation": r.get("explanation", []),
            })
        return out
    else:
        conn = _get_conn()
        q = "SELECT * FROM posts"
        params: list = []
        if sentiment:
            q += " WHERE sentiment = ?"
            params.append(sentiment)
        q += " ORDER BY timestamp DESC"
        if limit:
            q += " LIMIT ?"
            params.append(limit)
        rows = conn.execute(q, params).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = dict(r)
            d["explanation"] = json.loads(d.get("explanation") or "[]")
            d.setdefault("emotion", "neutral")
            d.setdefault("emotion_confidence", 0.0)
            out.append(d)
        return out


def get_all_posts_for_analytics() -> List[Dict]:
    if _use_supabase():
        sb = _get_sb()
        result = sb.table("posts").select("content,posted_at,sentiment,emotion").order("posted_at").execute()
        out = []
        for r in result.data:
            ts = r["posted_at"]
            if isinstance(ts, str):
                ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            out.append({
                "text": r["content"],
                "timestamp": ts,
                "sentiment": r["sentiment"],
                "emotion": r.get("emotion", "neutral"),
            })
        return out
    else:
        conn = _get_conn()
        rows = conn.execute(
            "SELECT text, timestamp, sentiment, emotion FROM posts ORDER BY timestamp"
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = dict(r)
            out.append({
                "text": d["text"],
                "timestamp": datetime.fromisoformat(d["timestamp"]),
                "sentiment": d["sentiment"],
                "emotion": d.get("emotion", "neutral"),
            })
        return out


def get_posts_with_emotions(limit: int = 500) -> List[Dict]:
    """Get posts with emotion data for the emotions dashboard."""
    if _use_supabase():
        sb = _get_sb()
        result = (
            sb.table("posts")
            .select("posted_at,emotion,emotion_confidence,sentiment")
            .order("posted_at", desc=True)
            .limit(limit)
            .execute()
        )
        return [
            {
                "timestamp": r["posted_at"],
                "emotion": r.get("emotion", "neutral"),
                "emotion_confidence": r.get("emotion_confidence", 0.0),
                "sentiment": r["sentiment"],
            }
            for r in result.data
        ]
    else:
        conn = _get_conn()
        rows = conn.execute(
            "SELECT timestamp, emotion, emotion_confidence, sentiment FROM posts ORDER BY timestamp DESC LIMIT ?",
            (limit,),
        ).fetchall()
        conn.close()
        return [
            {
                "timestamp": r["timestamp"],
                "emotion": r["emotion"] if r["emotion"] else "neutral",
                "emotion_confidence": r["emotion_confidence"] if r["emotion_confidence"] else 0.0,
                "sentiment": r["sentiment"],
            }
            for r in rows
        ]


def count_posts() -> int:
    if _use_supabase():
        sb = _get_sb()
        result = sb.table("posts").select("id", count="exact").execute()
        return result.count or 0
    else:
        conn = _get_conn()
        n = conn.execute("SELECT COUNT(*) AS n FROM posts").fetchone()["n"]
        conn.close()
        return n


# ----------------------------- incidents ----------------------------------

def upsert_incident(inc: Dict) -> int:
    """Insert an incident if one for this time bucket does not already exist."""
    if _use_supabase():
        sb = _get_sb()
        existing = (
            sb.table("incidents")
            .select("id")
            .eq("time_bucket", inc["time_bucket"])
            .execute()
        )
        data = {
            "time_bucket": inc["time_bucket"],
            "severity_score": inc["severity_score"],
            "priority": inc["priority"],
            "neg_volume": inc["neg_volume"],
            "total_volume": inc["total_volume"],
            "factors": inc["factors"],
            "topics": inc["topics"],
            "sample_posts": inc["sample_posts"],
            "ai_summary": inc.get("ai_summary"),
            "dominant_emotion": inc.get("dominant_emotion"),
            "status": inc.get("status", "open"),
        }
        if existing.data:
            iid = existing.data[0]["id"]
            sb.table("incidents").update(data).eq("id", iid).execute()
            return iid
        else:
            data["created_at"] = _utcnow()
            result = sb.table("incidents").insert(data).execute()
            return result.data[0]["id"] if result.data else 0
    else:
        conn = _get_conn()
        existing = conn.execute(
            "SELECT id FROM incidents WHERE time_bucket = ?", (inc["time_bucket"],)
        ).fetchone()
        if existing:
            conn.execute(
                """UPDATE incidents SET severity_score=?, priority=?, neg_volume=?,
                   total_volume=?, factors=?, topics=?, sample_posts=?,
                   ai_summary=?, dominant_emotion=? WHERE id=?""",
                (
                    inc["severity_score"],
                    inc["priority"],
                    inc["neg_volume"],
                    inc["total_volume"],
                    json.dumps(inc["factors"]),
                    json.dumps(inc["topics"]),
                    json.dumps(inc["sample_posts"]),
                    inc.get("ai_summary"),
                    inc.get("dominant_emotion"),
                    existing["id"],
                ),
            )
            conn.commit()
            iid = existing["id"]
        else:
            cur = conn.execute(
                """INSERT INTO incidents
                   (created_at, time_bucket, severity_score, priority, neg_volume,
                    total_volume, factors, topics, sample_posts, ai_summary,
                    dominant_emotion, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')""",
                (
                    _utcnow(),
                    inc["time_bucket"],
                    inc["severity_score"],
                    inc["priority"],
                    inc["neg_volume"],
                    inc["total_volume"],
                    json.dumps(inc["factors"]),
                    json.dumps(inc["topics"]),
                    json.dumps(inc["sample_posts"]),
                    inc.get("ai_summary"),
                    inc.get("dominant_emotion"),
                ),
            )
            conn.commit()
            iid = cur.lastrowid
        conn.close()
        return iid


def get_incidents() -> List[Dict]:
    if _use_supabase():
        sb = _get_sb()
        result = (
            sb.table("incidents")
            .select("*")
            .order("severity_score", desc=True)
            .order("created_at", desc=True)
            .execute()
        )
        incidents = []
        for r in result.data:
            r.setdefault("ai_summary", None)
            r.setdefault("dominant_emotion", None)
            comments_result = (
                sb.table("comments")
                .select("*")
                .eq("incident_id", r["id"])
                .order("created_at")
                .execute()
            )
            r["comments"] = comments_result.data
            incidents.append(r)
        return incidents
    else:
        conn = _get_conn()
        rows = conn.execute(
            "SELECT * FROM incidents ORDER BY severity_score DESC, created_at DESC"
        ).fetchall()
        incidents = []
        for r in rows:
            d = dict(r)
            d["factors"] = json.loads(d.get("factors") or "{}")
            d["topics"] = json.loads(d.get("topics") or "[]")
            d["sample_posts"] = json.loads(d.get("sample_posts") or "[]")
            d.setdefault("ai_summary", None)
            d.setdefault("dominant_emotion", None)
            comments = conn.execute(
                "SELECT * FROM comments WHERE incident_id = ? ORDER BY created_at",
                (d["id"],),
            ).fetchall()
            d["comments"] = [dict(cx) for cx in comments]
            incidents.append(d)
        conn.close()
        return incidents


def set_incident_status(incident_id, status: str) -> None:
    if _use_supabase():
        sb = _get_sb()
        sb.table("incidents").update({"status": status}).eq("id", incident_id).execute()
    else:
        conn = _get_conn()
        conn.execute("UPDATE incidents SET status=? WHERE id=?", (status, incident_id))
        conn.commit()
        conn.close()


# ----------------------------- comments -----------------------------------

def add_comment(incident_id, author: str, body: str, kind: str = "comment") -> Dict:
    if _use_supabase():
        sb = _get_sb()
        data = {
            "incident_id": incident_id,
            "author": author,
            "body": body,
            "kind": kind,
            "created_at": _utcnow(),
        }
        result = sb.table("comments").insert(data).execute()
        return result.data[0] if result.data else data
    else:
        conn = _get_conn()
        cur = conn.execute(
            """INSERT INTO comments(incident_id, author, body, kind, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (incident_id, author, body, kind, _utcnow()),
        )
        conn.commit()
        cid = cur.lastrowid
        row = conn.execute("SELECT * FROM comments WHERE id=?", (cid,)).fetchone()
        conn.close()
        return dict(row)


# ----------------------------- reset -----------------------------------

def reset_all() -> None:
    if _use_supabase():
        sb = _get_sb()
        sb.table("comments").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
        sb.table("incidents").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
        sb.table("posts").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    else:
        conn = _get_conn()
        conn.executescript(
            "DELETE FROM comments; DELETE FROM incidents; DELETE FROM posts;"
        )
        conn.commit()
        conn.close()
