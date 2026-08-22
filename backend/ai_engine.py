"""
AI Sentiment Engine
===================

Core AI component of the Social Sentiment Monitor (PulseGuard).

Architecture:
  PRIMARY   → Hugging Face Inference API (cardiffnlp/twitter-roberta-base-sentiment-latest
              + j-hartmann/emotion-english-distilroberta-base)
  FALLBACK  → VADER (Valence Aware Dictionary + sEntiment Reasoner) with domain lexicon

The system attempts the HF API first for production-grade transformer-based analysis.
If the API is unavailable, rate-limited, or the token is not configured, it falls
back to VADER seamlessly. VADER handles emojis, slang, punctuation emphasis,
capitalisation and negation out of the box.

We enrich VADER with a DOMAIN CRISIS LEXICON so operationally important words for
brand monitoring push sentiment/severity correctly.

Returns: label, confidence, emotion, emotion_confidence, compound, explanation
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Dict, List, Optional

import httpx
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

logger = logging.getLogger(__name__)

HF_SENTIMENT_URL = "https://api-inference.huggingface.co/models/cardiffnlp/twitter-roberta-base-sentiment-latest"
HF_EMOTION_URL = "https://api-inference.huggingface.co/models/j-hartmann/emotion-english-distilroberta-base"

MAX_RETRIES = 3
TIMEOUT_SECONDS = 10.0
BACKOFF_BASE = 1.5

# Domain-specific crisis words that matter for brand/product monitoring.
DOMAIN_LEXICON: Dict[str, float] = {
    "outage": -3.2,
    "down": -1.8,
    "crash": -2.6,
    "crashed": -2.6,
    "crashing": -2.6,
    "bug": -2.0,
    "buggy": -2.3,
    "broken": -2.6,
    "glitch": -1.9,
    "breach": -3.5,
    "hacked": -3.4,
    "leak": -2.8,
    "scam": -3.3,
    "fraud": -3.4,
    "lawsuit": -3.0,
    "refund": -2.2,
    "overcharged": -2.9,
    "unusable": -3.0,
    "lag": -1.6,
    "laggy": -1.8,
    "slow": -1.4,
    "downtime": -3.0,
    "error": -1.8,
    "errors": -1.8,
    "failed": -2.4,
    "failing": -2.4,
    "failure": -2.6,
    "unacceptable": -2.8,
    "disappointed": -2.2,
    "fix": 0.6,
    "fixed": 1.6,
    "resolved": 2.0,
    "restored": 2.2,
    "smooth": 1.8,
    "fast": 1.4,
    "reliable": 2.0,
    "love": 2.8,
    "amazing": 2.9,
}

HIGH_IMPACT_TERMS = {
    "outage", "breach", "hacked", "leak", "scam", "fraud", "lawsuit",
    "down", "downtime", "crash", "crashed", "unusable", "broken",
}

_analyzer = SentimentIntensityAnalyzer()
_analyzer.lexicon.update(DOMAIN_LEXICON)

_TOKEN_RE = re.compile(r"[#@]?[A-Za-z']+")


def _token_contributions(text: str) -> List[Dict]:
    """Return the tokens that most influenced the sentiment, for explainability."""
    contribs = []
    for tok in _TOKEN_RE.findall(text):
        base = tok.lower().strip("'")
        score = _analyzer.lexicon.get(base)
        if score is None:
            score = _analyzer.lexicon.get(tok.lower())
        if score:
            contribs.append({"token": tok, "weight": round(float(score), 2)})
    contribs.sort(key=lambda c: abs(c["weight"]), reverse=True)
    return contribs[:5]


def analyze_vader(text: str) -> Dict:
    """
    VADER-based sentiment analysis (synchronous fallback).

    Returns:
        label       -> "positive" | "neutral" | "negative"
        confidence  -> 0..1
        compound    -> raw VADER compound score in [-1, 1]
        emotion     -> "neutral" (VADER cannot detect emotions)
        emotion_confidence -> 0.0
        explanation -> list of {token, weight}
    """
    scores = _analyzer.polarity_scores(text or "")
    compound = scores["compound"]

    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"

    if label == "neutral":
        confidence = 1.0 - min(abs(compound) / 0.05, 1.0) * 0.5
    else:
        confidence = min(0.5 + abs(compound) / 2.0, 0.99)

    return {
        "label": label,
        "confidence": round(float(confidence), 3),
        "compound": round(float(compound), 4),
        "emotion": "neutral",
        "emotion_confidence": 0.0,
        "pos": scores["pos"],
        "neu": scores["neu"],
        "neg": scores["neg"],
        "explanation": _token_contributions(text or ""),
        "model": "vader",
    }


def analyze(text: str) -> Dict:
    """Synchronous analysis entry point (VADER only). Used by legacy code paths."""
    return analyze_vader(text)


async def _hf_request(client: httpx.AsyncClient, url: str, text: str, headers: dict) -> Optional[List]:
    """Make an HF Inference API request with retries and exponential backoff."""
    for attempt in range(MAX_RETRIES):
        try:
            response = await client.post(
                url,
                headers=headers,
                json={"inputs": text},
                timeout=TIMEOUT_SECONDS,
            )
            if response.status_code == 200:
                data = response.json()
                logger.debug(f"HF API success ({url.split('/')[-1]}): {data}")
                return data
            elif response.status_code == 503:
                # Model loading, retry after backoff
                wait = BACKOFF_BASE ** attempt
                logger.info(f"HF API model loading, retrying in {wait:.1f}s (attempt {attempt + 1}/{MAX_RETRIES})")
                await asyncio.sleep(wait)
            elif response.status_code == 429:
                wait = BACKOFF_BASE ** (attempt + 1)
                logger.warning(f"HF API rate limited, retrying in {wait:.1f}s")
                await asyncio.sleep(wait)
            else:
                logger.error(f"HF API error {response.status_code}: {response.text}")
                return None
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            wait = BACKOFF_BASE ** attempt
            logger.warning(f"HF API connection error ({type(e).__name__}), retry in {wait:.1f}s")
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(wait)
    return None


async def _hf_batch_request(client: httpx.AsyncClient, url: str, texts: List[str], headers: dict) -> Optional[List]:
    """Make a batched HF Inference API request."""
    for attempt in range(MAX_RETRIES):
        try:
            response = await client.post(
                url,
                headers=headers,
                json={"inputs": texts},
                timeout=TIMEOUT_SECONDS,
            )
            if response.status_code == 200:
                return response.json()
            elif response.status_code in (503, 429):
                wait = BACKOFF_BASE ** attempt
                await asyncio.sleep(wait)
            else:
                logger.error(f"HF batch API error {response.status_code}: {response.text}")
                return None
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(BACKOFF_BASE ** attempt)
    return None


async def analyze_async(text: str) -> Dict:
    """
    Primary async analysis path using HF Inference API with VADER fallback.

    Returns:
        label            -> "positive" | "neutral" | "negative"
        confidence       -> 0..1
        emotion          -> "anger" | "disgust" | "fear" | "joy" | "neutral" | "sadness" | "surprise"
        emotion_confidence -> 0..1
        compound         -> VADER compound score (always computed for compatibility)
        explanation      -> token contributions from VADER (for explainability)
        model            -> "hf-roberta" | "vader"
    """
    from app.config import get_settings
    settings = get_settings()

    vader_result = analyze_vader(text)

    if not settings.has_hf:
        return vader_result

    headers = {"Authorization": f"Bearer {settings.hf_api_token}"}

    try:
        async with httpx.AsyncClient() as client:
            sentiment_task = _hf_request(client, HF_SENTIMENT_URL, text, headers)
            emotion_task = _hf_request(client, HF_EMOTION_URL, text, headers)
            sentiment_data, emotion_data = await asyncio.gather(sentiment_task, emotion_task)

        if sentiment_data is None:
            logger.info("HF sentiment API unavailable, falling back to VADER")
            return vader_result

        # Parse sentiment response: [[{"label": "positive", "score": 0.92}, ...]]
        sentiment_scores = sentiment_data[0] if sentiment_data else []
        if not sentiment_scores:
            return vader_result

        best_sentiment = max(sentiment_scores, key=lambda x: x["score"])
        label = best_sentiment["label"].lower()
        confidence = round(best_sentiment["score"], 3)

        # Parse emotion response
        emotion = "neutral"
        emotion_confidence = 0.0
        if emotion_data and emotion_data[0]:
            emotion_scores = emotion_data[0]
            best_emotion = max(emotion_scores, key=lambda x: x["score"])
            emotion = best_emotion["label"].lower()
            emotion_confidence = round(best_emotion["score"], 3)

        logger.info(f"HF analysis: sentiment={label}({confidence}), emotion={emotion}({emotion_confidence})")

        return {
            "label": label,
            "confidence": confidence,
            "compound": vader_result["compound"],
            "emotion": emotion,
            "emotion_confidence": emotion_confidence,
            "pos": vader_result["pos"],
            "neu": vader_result["neu"],
            "neg": vader_result["neg"],
            "explanation": vader_result["explanation"],
            "model": "hf-roberta",
        }

    except Exception as e:
        logger.error(f"HF analysis failed ({type(e).__name__}: {e}), falling back to VADER")
        return vader_result


async def analyze_batch_async(texts: List[str]) -> List[Dict]:
    """
    Batch analysis of multiple texts. Attempts HF batch API first, falls back
    to per-text VADER if HF is unavailable.
    """
    from app.config import get_settings
    settings = get_settings()

    if not settings.has_hf or not texts:
        return [analyze_vader(t) for t in texts]

    headers = {"Authorization": f"Bearer {settings.hf_api_token}"}

    try:
        async with httpx.AsyncClient() as client:
            sentiment_task = _hf_batch_request(client, HF_SENTIMENT_URL, texts, headers)
            emotion_task = _hf_batch_request(client, HF_EMOTION_URL, texts, headers)
            sentiment_data, emotion_data = await asyncio.gather(sentiment_task, emotion_task)

        if sentiment_data is None:
            logger.info("HF batch API unavailable, falling back to VADER for batch")
            return [analyze_vader(t) for t in texts]

        results = []
        for i, text in enumerate(texts):
            vader_result = analyze_vader(text)

            # Parse sentiment
            if i < len(sentiment_data) and sentiment_data[i]:
                sent_scores = sentiment_data[i]
                best_sent = max(sent_scores, key=lambda x: x["score"])
                label = best_sent["label"].lower()
                confidence = round(best_sent["score"], 3)
            else:
                label = vader_result["label"]
                confidence = vader_result["confidence"]

            # Parse emotion
            emotion = "neutral"
            emotion_confidence = 0.0
            if emotion_data and i < len(emotion_data) and emotion_data[i]:
                emo_scores = emotion_data[i]
                best_emo = max(emo_scores, key=lambda x: x["score"])
                emotion = best_emo["label"].lower()
                emotion_confidence = round(best_emo["score"], 3)

            results.append({
                "label": label,
                "confidence": confidence,
                "compound": vader_result["compound"],
                "emotion": emotion,
                "emotion_confidence": emotion_confidence,
                "pos": vader_result["pos"],
                "neu": vader_result["neu"],
                "neg": vader_result["neg"],
                "explanation": vader_result["explanation"],
                "model": "hf-roberta",
            })

        return results

    except Exception as e:
        logger.error(f"HF batch analysis failed ({type(e).__name__}: {e}), falling back to VADER")
        return [analyze_vader(t) for t in texts]


if __name__ == "__main__":
    samples = [
        "The app is completely DOWN again!! Total outage, can't log in 😡",
        "Love the new update, super smooth and fast ❤️",
        "Meh, it's okay I guess. Nothing special.",
        "Data breach?! My account got hacked, this is unacceptable.",
    ]
    for s in samples:
        print(s)
        print("  ->", analyze(s))
