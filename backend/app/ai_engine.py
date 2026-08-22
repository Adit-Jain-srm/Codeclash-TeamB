"""
AI Sentiment & Emotion Engine (Upgraded)
=========================================

Dual-model AI pipeline:
  1. Sentiment: cardiffnlp/twitter-roberta-base-sentiment-latest (HF Inference API)
  2. Emotion: j-hartmann/emotion-english-distilroberta-base (HF Inference API)
  3. Fallback: VADER + domain crisis lexicon (offline, deterministic)

The system always returns results - HF API for production quality,
VADER as instant fallback when API is unavailable.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional

import httpx
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from app.config import get_settings

logger = logging.getLogger(__name__)

# HF Inference API endpoints
HF_SENTIMENT_URL = "https://api-inference.huggingface.co/models/cardiffnlp/twitter-roberta-base-sentiment-latest"
HF_EMOTION_URL = "https://api-inference.huggingface.co/models/j-hartmann/emotion-english-distilroberta-base"

# Domain-specific crisis lexicon for VADER enhancement
DOMAIN_LEXICON: Dict[str, float] = {
    "outage": -3.2, "down": -1.8, "crash": -2.6, "crashed": -2.6,
    "crashing": -2.6, "bug": -2.0, "buggy": -2.3, "broken": -2.6,
    "glitch": -1.9, "breach": -3.5, "hacked": -3.4, "leak": -2.8,
    "scam": -3.3, "fraud": -3.4, "lawsuit": -3.0, "refund": -2.2,
    "overcharged": -2.9, "unusable": -3.0, "lag": -1.6, "laggy": -1.8,
    "slow": -1.4, "downtime": -3.0, "error": -1.8, "errors": -1.8,
    "failed": -2.4, "failing": -2.4, "failure": -2.6, "unacceptable": -2.8,
    "disappointed": -2.2, "fix": 0.6, "fixed": 1.6, "resolved": 2.0,
    "restored": 2.2, "smooth": 1.8, "fast": 1.4, "reliable": 2.0,
    "love": 2.8, "amazing": 2.9,
}

HIGH_IMPACT_TERMS = {
    "outage", "breach", "hacked", "leak", "scam", "fraud", "lawsuit",
    "down", "downtime", "crash", "crashed", "unusable", "broken",
}

_analyzer = SentimentIntensityAnalyzer()
_analyzer.lexicon.update(DOMAIN_LEXICON)
_TOKEN_RE = re.compile(r"[#@]?[A-Za-z']+")


def _token_contributions(text: str) -> List[Dict]:
    """Return tokens that most influenced sentiment (explainability)."""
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
    """VADER-based fallback analysis (offline, fast, deterministic)."""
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
        "emotion": None,
        "emotion_confidence": None,
        "explanation": _token_contributions(text or ""),
        "model": "vader",
    }


# Legacy sync interface (backward compat with existing code)
def analyze(text: str) -> Dict:
    """Synchronous analysis using VADER. Used by existing endpoints."""
    return analyze_vader(text)


async def analyze_with_hf(text: str) -> Dict:
    """
    Full AI analysis: HF sentiment + HF emotion with VADER fallback.

    Returns:
        label: positive/neutral/negative
        confidence: 0-1
        emotion: anger/disgust/fear/joy/neutral/sadness/surprise
        emotion_confidence: 0-1
        compound: VADER compound (always computed for compatibility)
        explanation: token contributions
        model: "hf" or "vader"
    """
    settings = get_settings()
    vader_result = analyze_vader(text)

    if not settings.use_hf_api:
        return vader_result

    headers = {"Authorization": f"Bearer {settings.hf_api_token}"}
    sentiment_result = None
    emotion_result = None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Parallel calls for sentiment and emotion
            sentiment_resp, emotion_resp = await _call_hf_parallel(
                client, headers, text
            )
            sentiment_result = _parse_sentiment(sentiment_resp)
            emotion_result = _parse_emotion(emotion_resp)
    except Exception as e:
        logger.warning(f"HF API failed, using VADER fallback: {e}")
        return vader_result

    if not sentiment_result:
        return vader_result

    return {
        "label": sentiment_result["label"],
        "confidence": sentiment_result["confidence"],
        "compound": vader_result["compound"],
        "emotion": emotion_result["emotion"] if emotion_result else None,
        "emotion_confidence": emotion_result["confidence"] if emotion_result else None,
        "explanation": vader_result["explanation"],
        "model": "hf",
    }


async def analyze_batch(texts: List[str]) -> List[Dict]:
    """Batch analysis - processes multiple texts efficiently."""
    settings = get_settings()

    if not settings.use_hf_api:
        return [analyze_vader(t) for t in texts]

    headers = {"Authorization": f"Bearer {settings.hf_api_token}"}
    results = []

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            # HF API supports batch inputs
            sent_resp = await _call_hf_with_retry(
                client, HF_SENTIMENT_URL, headers, {"inputs": texts}
            )
            emo_resp = await _call_hf_with_retry(
                client, HF_EMOTION_URL, headers, {"inputs": texts}
            )

            for i, text in enumerate(texts):
                vader = analyze_vader(text)
                sent = _parse_sentiment_single(sent_resp[i]) if sent_resp and i < len(sent_resp) else None
                emo = _parse_emotion_single(emo_resp[i]) if emo_resp and i < len(emo_resp) else None

                if sent:
                    results.append({
                        "label": sent["label"],
                        "confidence": sent["confidence"],
                        "compound": vader["compound"],
                        "emotion": emo["emotion"] if emo else None,
                        "emotion_confidence": emo["confidence"] if emo else None,
                        "explanation": vader["explanation"],
                        "model": "hf",
                    })
                else:
                    results.append(vader)
    except Exception as e:
        logger.warning(f"HF batch API failed, using VADER fallback: {e}")
        results = [analyze_vader(t) for t in texts]

    return results


async def _call_hf_parallel(client: httpx.AsyncClient, headers: dict, text: str):
    """Call both HF models in parallel for a single text."""
    import asyncio
    sent_task = _call_hf_with_retry(client, HF_SENTIMENT_URL, headers, {"inputs": text})
    emo_task = _call_hf_with_retry(client, HF_EMOTION_URL, headers, {"inputs": text})
    return await asyncio.gather(sent_task, emo_task, return_exceptions=True)


async def _call_hf_with_retry(
    client: httpx.AsyncClient,
    url: str,
    headers: dict,
    payload: dict,
    max_retries: int = 3,
) -> Optional[list]:
    """Call HF API with exponential backoff retry."""
    import asyncio

    for attempt in range(max_retries):
        try:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code == 503:
                # Model loading, wait and retry
                wait = min(2 ** attempt * 5, 20)
                logger.info(f"HF model loading, retrying in {wait}s...")
                await asyncio.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            if attempt == max_retries - 1:
                logger.error(f"HF API failed after {max_retries} attempts: {e}")
                return None
        except Exception as e:
            if attempt == max_retries - 1:
                logger.error(f"HF API error: {e}")
                return None
            await asyncio.sleep(2 ** attempt)
    return None


def _parse_sentiment(response) -> Optional[Dict]:
    """Parse HF sentiment model response."""
    if isinstance(response, Exception) or response is None:
        return None
    return _parse_sentiment_single(response[0] if isinstance(response[0], list) else response)


def _parse_sentiment_single(scores: list) -> Optional[Dict]:
    """Parse a single sentiment result from HF."""
    if not scores:
        return None
    # Find highest scoring label
    best = max(scores, key=lambda x: x["score"])
    return {"label": best["label"].lower(), "confidence": round(best["score"], 3)}


def _parse_emotion(response) -> Optional[Dict]:
    """Parse HF emotion model response."""
    if isinstance(response, Exception) or response is None:
        return None
    return _parse_emotion_single(response[0] if isinstance(response[0], list) else response)


def _parse_emotion_single(scores: list) -> Optional[Dict]:
    """Parse a single emotion result from HF."""
    if not scores:
        return None
    best = max(scores, key=lambda x: x["score"])
    return {"emotion": best["label"].lower(), "confidence": round(best["score"], 3)}
