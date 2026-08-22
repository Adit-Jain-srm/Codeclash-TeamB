"""
Analytics: spike detection, topic extraction, and incident severity scoring.

These implement the ADVANCED (optional) feature set from the brief:
  1. Negative Sentiment Spike Detection  (moving average + rate-of-change + z-score)
  2. Keyword / Topic Extraction          (TF-IDF over negative posts)
  3. Incident Severity Scoring           (volume + velocity + keyword importance)
"""

from __future__ import annotations

import math
import re
from collections import Counter
from datetime import datetime, timedelta
from typing import List, Dict, Optional

from ai_engine import HIGH_IMPACT_TERMS


# ---------------------------------------------------------------------------
# Time bucketing
# ---------------------------------------------------------------------------
def bucket_series(posts: List[Dict], bucket_minutes: int = 60) -> List[Dict]:
    """
    Group posts into time buckets and count sentiment per bucket.
    Returns a chronologically ordered list of buckets.
    """
    if not posts:
        return []

    def floor_time(ts: datetime) -> datetime:
        discard = timedelta(
            minutes=ts.minute % bucket_minutes,
            seconds=ts.second,
            microseconds=ts.microsecond,
        )
        return ts - discard

    buckets: Dict[datetime, Dict] = {}
    for p in posts:
        ts = p["timestamp"]
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts)
        key = floor_time(ts)
        b = buckets.setdefault(
            key, {"time": key, "positive": 0, "neutral": 0, "negative": 0, "total": 0}
        )
        b[p["sentiment"]] += 1
        b["total"] += 1

    ordered = sorted(buckets.values(), key=lambda b: b["time"])
    for b in ordered:
        b["neg_ratio"] = round(b["negative"] / b["total"], 3) if b["total"] else 0.0
        b["time"] = b["time"].isoformat()
    return ordered


# ---------------------------------------------------------------------------
# Spike detection
# ---------------------------------------------------------------------------
def detect_spikes(series: List[Dict], window: int = 3, z_threshold: float = 1.5) -> List[Dict]:
    """
    Detect buckets where NEGATIVE volume spikes vs. a trailing moving average.

    We combine three signals (smart trade-off, cheap + robust):
      - Moving average baseline of the previous `window` buckets
      - Rate-of-change vs. the immediately previous bucket
      - Z-score of the current bucket vs. the trailing window (statistical anomaly)

    A bucket is flagged when its negative count clearly exceeds the baseline.
    """
    spikes = []
    neg_counts = [b["negative"] for b in series]

    for i in range(len(series)):
        if i < window:
            continue
        trail = neg_counts[i - window:i]
        avg = sum(trail) / len(trail)
        std = math.sqrt(sum((x - avg) ** 2 for x in trail) / len(trail)) or 1.0
        current = neg_counts[i]
        prev = neg_counts[i - 1] if i > 0 else 0

        z = (current - avg) / std
        roc = (current - prev) / (prev + 1)  # rate of change vs previous bucket

        is_spike = (
            current >= 3                       # ignore trivially small counts
            and z >= z_threshold               # statistically anomalous
            and current > avg + 1              # meaningfully above baseline
        )
        if is_spike:
            spikes.append(
                {
                    "time": series[i]["time"],
                    "negative": current,
                    "baseline_avg": round(avg, 2),
                    "z_score": round(z, 2),
                    "rate_of_change": round(roc, 2),
                    "neg_ratio": series[i]["neg_ratio"],
                }
            )
    return spikes


# ---------------------------------------------------------------------------
# Topic / keyword extraction
# ---------------------------------------------------------------------------
# Common English stop-words + demo-noise words we don't want as "topics".
_STOPWORDS = {
    "the", "and", "for", "are", "but", "not", "you", "your", "with", "this",
    "that", "have", "has", "had", "was", "were", "will", "just", "get", "got",
    "its", "it's", "im", "i'm", "cant", "can't", "dont", "don't", "app",
    "brand", "a", "an", "of", "to", "in", "on", "at", "is", "it", "my", "me",
    "i", "so", "no", "be", "do", "if", "or", "as", "we", "us", "am", "up",
    "out", "now", "all", "any", "too", "who", "why", "how", "can", "still",
    "they", "them", "there", "here", "what", "when", "been", "from", "about",
    "again", "only", "even", "like", "know", "anyone", "whole", "single",
}

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z']+")


def _tokenize(text: str) -> List[str]:
    return [
        w
        for w in (m.lower().strip("'") for m in _WORD_RE.findall(text))
        if len(w) > 2 and w not in _STOPWORDS
    ]


def extract_topics(
    texts: List[str], top_n: int = 8, exclude: Optional[set] = None
) -> List[Dict]:
    """
    Extract the most salient keywords from a set of posts using TF-IDF
    (implemented in pure Python to keep the prototype dependency-light).

    TF-IDF rewards terms that are frequent within the post set but not so
    generic they appear everywhere, surfacing the words that best explain
    WHY sentiment is changing.
    """
    docs = [_tokenize(t) for t in texts if t and t.strip()]
    docs = [d for d in docs if d]
    if not docs:
        return []

    n_docs = len(docs)
    # Document frequency per term.
    df: Counter = Counter()
    for d in docs:
        for term in set(d):
            df[term] += 1

    # Aggregate TF-IDF across all documents.
    scores: Dict[str, float] = {}
    for d in docs:
        tf = Counter(d)
        length = len(d) or 1
        for term, count in tf.items():
            idf = math.log((1 + n_docs) / (1 + df[term])) + 1.0
            scores[term] = scores.get(term, 0.0) + (count / length) * idf

    exclude = exclude or set()
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    out = [
        {"term": t, "score": round(s, 3)}
        for t, s in ranked
        if t not in exclude
    ]
    return out[:top_n]


# ---------------------------------------------------------------------------
# Incident severity scoring
# ---------------------------------------------------------------------------
def severity_score(
    neg_volume: int,
    rate_of_change: float,
    topics: List[Dict],
    total_volume: int,
    texts: Optional[List[str]] = None,
) -> Dict:
    """
    Compute a 0-100 severity score for an incident from three factors:

      Volume     : how many negative posts (log-scaled so it doesn't dominate)
      Velocity   : how fast negativity is rising (rate of change)
      Keyword    : presence of high-impact crisis terms (outage/breach/...)

    Returns the score, a P1-P4 priority label, and the factor breakdown so the
    result is explainable and rankable.
    """
    # Volume factor (0..40): log scale, saturates gracefully.
    volume_factor = min(40.0, 40.0 * math.log1p(neg_volume) / math.log1p(50))

    # Velocity factor (0..30): rate of change, clamped.
    velocity_factor = min(30.0, max(0.0, rate_of_change) * 15.0)

    # Keyword importance factor (0..30): weight high-impact crisis terms.
    # We scan both the extracted topics AND the raw post text so crisis words
    # (outage/breach/...) are caught even if the brand name dominates TF-IDF.
    hit_terms = set()
    for t in topics:
        for w in t["term"].split():
            if w in HIGH_IMPACT_TERMS:
                hit_terms.add(w)
    for txt in texts or []:
        for w in _WORD_RE.findall(txt.lower()):
            if w in HIGH_IMPACT_TERMS:
                hit_terms.add(w)
    keyword_factor = min(30.0, len(hit_terms) * 12.0)

    score = round(volume_factor + velocity_factor + keyword_factor, 1)

    if score >= 75:
        priority = "P1 - Critical"
    elif score >= 50:
        priority = "P2 - High"
    elif score >= 30:
        priority = "P3 - Medium"
    else:
        priority = "P4 - Low"

    return {
        "score": score,
        "priority": priority,
        "factors": {
            "volume": round(volume_factor, 1),
            "velocity": round(velocity_factor, 1),
            "keyword_importance": round(keyword_factor, 1),
        },
        "neg_volume": neg_volume,
        "total_volume": total_volume,
    }
