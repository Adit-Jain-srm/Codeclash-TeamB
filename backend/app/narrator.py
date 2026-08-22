"""
AI Incident Narrator - OpenRouter Integration.

Generates human-readable 2-sentence incident summaries by feeding
negative post clusters to a free LLM via OpenRouter.
"""

from __future__ import annotations

import logging
from typing import Optional

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


async def generate_incident_summary(
    negative_posts: list[str],
    emotion_distribution: dict[str, int],
    keyword: Optional[str] = None,
) -> Optional[str]:
    """
    Generate a 2-sentence incident summary using OpenRouter free tier.

    Args:
        negative_posts: List of negative post texts from the spike window.
        emotion_distribution: Dict mapping emotion -> count for context.
        keyword: The brand/keyword that triggered the incident.

    Returns:
        A 2-sentence summary string, or None if generation fails.
    """
    settings = get_settings()
    if not settings.use_openrouter:
        return _fallback_summary(negative_posts, emotion_distribution)

    dominant_emotion = max(emotion_distribution, key=emotion_distribution.get) if emotion_distribution else "negative"
    sample_posts = negative_posts[:10]

    prompt = (
        f"You are a brand monitoring analyst. Summarize these {len(negative_posts)} "
        f"negative social media posts into a concise 2-sentence incident report. "
        f"Include what the issue is and its likely impact on users.\n\n"
        f"Brand/Keyword: {keyword or 'unknown'}\n"
        f"Dominant emotion: {dominant_emotion}\n\n"
        f"Sample posts:\n"
        + "\n".join(f'- "{p}"' for p in sample_posts)
        + "\n\nWrite exactly 2 sentences. Be specific about the technical issue if apparent."
    )

    headers = {
        "Authorization": f"Bearer {settings.openrouter_api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://pulseguard.vercel.app",
        "X-Title": "PulseGuard Sentiment Monitor",
    }
    payload = {
        "model": "mistralai/mistral-7b-instruct:free",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 150,
        "temperature": 0.3,
    }

    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(OPENROUTER_URL, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                content = data["choices"][0]["message"]["content"].strip()
                logger.info(f"AI Narrator generated summary ({len(content)} chars)")
                return content
        except httpx.HTTPStatusError as e:
            logger.warning(f"OpenRouter HTTP error (attempt {attempt+1}): {e.response.status_code}")
            if attempt == 2:
                return _fallback_summary(negative_posts, emotion_distribution)
        except Exception as e:
            logger.warning(f"OpenRouter error (attempt {attempt+1}): {e}")
            if attempt == 2:
                return _fallback_summary(negative_posts, emotion_distribution)

    return _fallback_summary(negative_posts, emotion_distribution)


def _fallback_summary(posts: list[str], emotions: dict[str, int]) -> str:
    """Template-based fallback when LLM is unavailable."""
    count = len(posts)
    dominant = max(emotions, key=emotions.get) if emotions else "negative"
    sample = posts[0][:80] if posts else "multiple issues reported"
    return (
        f"Detected spike of {count} negative posts with predominantly {dominant} sentiment. "
        f"Users are reporting: \"{sample}...\""
    )
