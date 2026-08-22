"""
Mock social-media data generator.

The brief allows mock data. We generate a REALISTIC, STORY-DRIVEN stream so the
demo clearly shows the system detecting a crisis:

  Phase 1 (calm)   : mostly positive/neutral chatter about the brand.
  Phase 2 (spike)  : a simulated outage -> flood of negative posts.
  Phase 3 (recovery): mixed posts as the issue gets "fixed".

Timestamps are spread over the last few hours so hourly trend + spike detection
have something to work with.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import List, Dict

def _brand_variants(brand: str) -> List[str]:
    """Build natural display variants of a brand for realistic post text.

    e.g. "nimbuspay" -> ["Nimbuspay", "nimbuspay", "@Nimbuspay"]
    Handles multi-word brands too, e.g. "acme corp" -> "@AcmeCorp".
    """
    clean = brand.strip()
    title = clean.title()
    handle = "@" + "".join(w.capitalize() for w in clean.split())
    return [title, clean, handle]

POSITIVE = [
    "Just tried {b} and honestly it's super smooth and fast! Love it ❤️",
    "{b} customer support resolved my issue in minutes. Amazing service!",
    "Honestly {b} is the most reliable one I've used.",
    "The new {b} update is fantastic, everything feels so clean now.",
    "Switched to {b} last month, zero complaints. Highly recommend 👍",
    "{b} rewards are actually generous, pleasantly surprised.",
    "My experience with {b} today was excellent. So convenient!",
]

NEUTRAL = [
    "Anyone know if {b} supports the new feature? Asking for a friend.",
    "Just signed up for {b}, setting up my account now.",
    "Is {b} available in Europe yet? Considering trying it.",
    "{b} vs the competition — what do you all use?",
    "Updated my {b} today. Let's see how it goes.",
    "Does {b} charge extra for premium plans?",
]

NEGATIVE = [
    "{b} is completely DOWN again!! Can't log in, total outage 😡",
    "{b} charged me twice and won't refund. This is unacceptable.",
    "Tried {b} 3 times and it failed, so buggy right now. Fix this!",
    "Is {b} having an outage? Nothing loads, endless errors.",
    "Worst experience with {b}. Order stuck and support is silent.",
    "{b} crashed on me and took my money. Absolute nightmare.",
    "Serious security concern — got a weird login alert on {b}. Data breach??",
    "{b} down for me too. Whole system seems broken this morning.",
    "So laggy and slow today, {b} can barely load anything.",
    "Refund still not processed after a week. {b} is a scam at this point.",
]

RECOVERY = [
    "Looks like {b} is back up now, finally working again.",
    "{b} issue seems resolved for me, thanks for the quick fix.",
    "Still shaky but {b} is slowly recovering I think.",
    "Got my refund from {b} finally. Took a while though.",
    "{b} support reached out and fixed my account. Appreciated.",
]

SOURCES = ["Twitter", "Reddit", "Twitter", "Twitter", "Reddit", "Mastodon"]


def _mk(text_pool, brand, variants, ts, ext_i) -> Dict:
    b = random.choice(variants)
    return {
        "external_id": f"mock-{ext_i}",
        "text": random.choice(text_pool).format(b=b),
        "source": random.choice(SOURCES),
        "timestamp": ts.isoformat(),
        "matched_keyword": brand,
    }


def generate(brand: str = "nimbuspay", hours: int = 6) -> List[Dict]:
    """Generate a story-driven stream of posts about `brand`, ending 'now'."""
    brand = (brand or "nimbuspay").strip().lower()
    variants = _brand_variants(brand)
    now = datetime.now().replace(second=0, microsecond=0)
    start = now - timedelta(hours=hours)
    posts: List[Dict] = []
    i = 0

    # Phase 1: calm chatter across the earlier hours.
    calm_end = start + timedelta(hours=hours - 2)
    t = start
    while t < calm_end:
        for _ in range(random.randint(1, 3)):
            pool = random.choices(
                [POSITIVE, NEUTRAL, NEGATIVE], weights=[0.5, 0.4, 0.1]
            )[0]
            jitter = timedelta(minutes=random.randint(0, 59))
            posts.append(_mk(pool, brand, variants, t + jitter, i)); i += 1
        t += timedelta(hours=1)

    # Phase 2: the outage spike (last ~2 hours, heavy negativity).
    spike_start = calm_end
    t = spike_start
    while t < now - timedelta(minutes=30):
        for _ in range(random.randint(6, 11)):
            pool = random.choices(
                [NEGATIVE, NEUTRAL, POSITIVE], weights=[0.8, 0.15, 0.05]
            )[0]
            jitter = timedelta(minutes=random.randint(0, 29))
            posts.append(_mk(pool, brand, variants, t + jitter, i)); i += 1
        t += timedelta(minutes=30)

    # Phase 3: recovery in the final 30 minutes.
    t = now - timedelta(minutes=30)
    for _ in range(random.randint(4, 7)):
        pool = random.choices(
            [RECOVERY, POSITIVE, NEGATIVE], weights=[0.6, 0.2, 0.2]
        )[0]
        jitter = timedelta(minutes=random.randint(0, 29))
        posts.append(_mk(pool, brand, variants, t + jitter, i)); i += 1

    posts.sort(key=lambda p: p["timestamp"])
    return posts


if __name__ == "__main__":
    for p in generate()[:5]:
        print(p)
