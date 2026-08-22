"""
SQLite persistence layer.

Schema (ER summary):

  keywords(id, term, created_at)
      - brand/keyword tracking configuration.

  posts(id, external_id, text, source, timestamp, matched_keyword,
        sentiment, confidence, compound, explanation)
      - every ingested & AI-scored social post.

  incidents(id, created_at, time_bucket, severity_score, priority,
            neg_volume, total_volume, factors, topics, sample_posts, status)
      - a detected negative-sentiment spike, with severity + evidence.

  comments(id, incident_id -> incidents.id, author, body, kind, created_at)
      - collaboration: comments and action notes on an incident.

Relationships:
  incidents 1 ── * comments
  keywords  configure which posts get processed.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime
from typing import List, Dict, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "sentiment.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = get_conn()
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
    conn.close()


# ----------------------------- keywords -----------------------------------
def add_keyword(term: str) -> None:
    conn = get_conn()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO keywords(term, created_at) VALUES (?, ?)",
            (term.lower().strip(), datetime.utcnow().isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def remove_keyword(term: str) -> None:
    conn = get_conn()
    conn.execute("DELETE FROM keywords WHERE term = ?", (term.lower().strip(),))
    conn.commit()
    conn.close()


def get_keywords() -> List[str]:
    conn = get_conn()
    rows = conn.execute("SELECT term FROM keywords ORDER BY term").fetchall()
    conn.close()
    return [r["term"] for r in rows]


# ------------------------------- posts ------------------------------------
def insert_post(post: Dict) -> int:
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO posts
           (external_id, text, source, timestamp, matched_keyword,
            sentiment, confidence, compound, explanation)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            post.get("external_id"),
            post["text"],
            post["source"],
            post["timestamp"],
            post.get("matched_keyword"),
            post["sentiment"],
            post.get("confidence"),
            post.get("compound"),
            json.dumps(post.get("explanation", [])),
        ),
    )
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return pid


def get_posts(limit: Optional[int] = None, sentiment: Optional[str] = None) -> List[Dict]:
    conn = get_conn()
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
        out.append(d)
    return out


def get_all_posts_for_analytics() -> List[Dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT text, timestamp, sentiment FROM posts ORDER BY timestamp"
    ).fetchall()
    conn.close()
    out = []
    for r in rows:
        out.append(
            {
                "text": r["text"],
                "timestamp": datetime.fromisoformat(r["timestamp"]),
                "sentiment": r["sentiment"],
            }
        )
    return out


def count_posts() -> int:
    conn = get_conn()
    n = conn.execute("SELECT COUNT(*) AS n FROM posts").fetchone()["n"]
    conn.close()
    return n


# ----------------------------- incidents ----------------------------------
def upsert_incident(inc: Dict) -> int:
    """Insert an incident if one for this time bucket does not already exist."""
    conn = get_conn()
    existing = conn.execute(
        "SELECT id FROM incidents WHERE time_bucket = ?", (inc["time_bucket"],)
    ).fetchone()
    if existing:
        conn.execute(
            """UPDATE incidents SET severity_score=?, priority=?, neg_volume=?,
               total_volume=?, factors=?, topics=?, sample_posts=? WHERE id=?""",
            (
                inc["severity_score"],
                inc["priority"],
                inc["neg_volume"],
                inc["total_volume"],
                json.dumps(inc["factors"]),
                json.dumps(inc["topics"]),
                json.dumps(inc["sample_posts"]),
                existing["id"],
            ),
        )
        conn.commit()
        iid = existing["id"]
    else:
        cur = conn.execute(
            """INSERT INTO incidents
               (created_at, time_bucket, severity_score, priority, neg_volume,
                total_volume, factors, topics, sample_posts, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')""",
            (
                datetime.utcnow().isoformat(),
                inc["time_bucket"],
                inc["severity_score"],
                inc["priority"],
                inc["neg_volume"],
                inc["total_volume"],
                json.dumps(inc["factors"]),
                json.dumps(inc["topics"]),
                json.dumps(inc["sample_posts"]),
            ),
        )
        conn.commit()
        iid = cur.lastrowid
    conn.close()
    return iid


def get_incidents() -> List[Dict]:
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM incidents ORDER BY severity_score DESC, created_at DESC"
    ).fetchall()
    incidents = []
    for r in rows:
        d = dict(r)
        d["factors"] = json.loads(d.get("factors") or "{}")
        d["topics"] = json.loads(d.get("topics") or "[]")
        d["sample_posts"] = json.loads(d.get("sample_posts") or "[]")
        comments = conn.execute(
            "SELECT * FROM comments WHERE incident_id = ? ORDER BY created_at",
            (d["id"],),
        ).fetchall()
        d["comments"] = [dict(cx) for cx in comments]
        incidents.append(d)
    conn.close()
    return incidents


def set_incident_status(incident_id: int, status: str) -> None:
    conn = get_conn()
    conn.execute("UPDATE incidents SET status=? WHERE id=?", (status, incident_id))
    conn.commit()
    conn.close()


# ----------------------------- comments -----------------------------------
def add_comment(incident_id: int, author: str, body: str, kind: str = "comment") -> Dict:
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO comments(incident_id, author, body, kind, created_at)
           VALUES (?, ?, ?, ?, ?)""",
        (incident_id, author, body, kind, datetime.utcnow().isoformat()),
    )
    conn.commit()
    cid = cur.lastrowid
    row = conn.execute("SELECT * FROM comments WHERE id=?", (cid,)).fetchone()
    conn.close()
    return dict(row)


def reset_all() -> None:
    conn = get_conn()
    conn.executescript(
        "DELETE FROM comments; DELETE FROM incidents; DELETE FROM posts;"
    )
    conn.commit()
    conn.close()
