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

BRANDS = ["NimbusPay", "nimbuspay", "@NimbusPay"]

POSITIVE = [
    "Just used {b} to split the bill, super smooth and fast! Love it ❤️",
    "{b} customer support resolved my issue in minutes. Amazing service!",
    "Honestly {b} is the most reliable payment app I've used.",
    "The new {b} update is fantastic, UI feels so clean now.",
    "Switched to {b} last month, zero complaints. Highly recommend 👍",
    "{b} cashback rewards are actually generous, pleasantly surprised.",
    "Sent money abroad with {b}, arrived instantly. So convenient!",
]

NEUTRAL = [
    "Anyone know if {b} supports UPI autopay? Asking for a friend.",
    "Just downloaded {b}, setting up my account now.",
    "Is {b} available in Europe yet? Considering trying it.",
    "{b} vs the competition — what do you all use?",
    "Updated my {b} app today. Let's see how it goes.",
    "Does {b} charge a fee for international transfers?",
]

NEGATIVE = [
    "The {b} app is completely DOWN again!! Can't log in, total outage 😡",
    "{b} charged me twice and won't refund. This is unacceptable.",
    "Payment failed 3 times on {b}, so buggy right now. Fix this!",
    "Is {b} having an outage? Nothing loads, endless errors.",
    "Worst experience with {b}. Transaction stuck and support is silent.",
    "{b} crashed mid-payment and took my money. Absolute nightmare.",
    "Serious security concern — got a weird login alert on {b}. Data breach??",
    "{b} down for me too. Whole system seems broken this morning.",
    "So laggy and slow today, {b} can barely process a single payment.",
    "Refund still not processed after a week. {b} is a scam at this point.",
]

RECOVERY = [
    "Looks like {b} is back up now, payment finally went through.",
    "{b} issue seems resolved for me, thanks for the quick fix.",
    "Still shaky but {b} is slowly recovering I think.",
    "Got my refund from {b} finally. Took a while though.",
    "{b} support reached out and fixed my account. Appreciated.",
]

SOURCES = ["Twitter", "Reddit", "Twitter", "Twitter", "Reddit", "Mastodon"]


def _mk(text_pool, brand, ts, ext_i) -> Dict:
    b = random.choice(BRANDS)
    return {
        "external_id": f"mock-{ext_i}",
        "text": random.choice(text_pool).format(b=b),
        "source": random.choice(SOURCES),
        "timestamp": ts.isoformat(),
        "matched_keyword": brand,
    }


def generate(brand: str = "nimbuspay", hours: int = 6) -> List[Dict]:
    """Generate a story-driven stream of posts ending 'now'."""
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
            posts.append(_mk(pool, brand, t + jitter, i)); i += 1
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
            posts.append(_mk(pool, brand, t + jitter, i)); i += 1
        t += timedelta(minutes=30)

    # Phase 3: recovery in the final 30 minutes.
    t = now - timedelta(minutes=30)
    for _ in range(random.randint(4, 7)):
        pool = random.choices(
            [RECOVERY, POSITIVE, NEGATIVE], weights=[0.6, 0.2, 0.2]
        )[0]
        jitter = timedelta(minutes=random.randint(0, 29))
        posts.append(_mk(pool, brand, t + jitter, i)); i += 1

    posts.sort(key=lambda p: p["timestamp"])
    return posts


if __name__ == "__main__":
    for p in generate()[:5]:
        print(p)
