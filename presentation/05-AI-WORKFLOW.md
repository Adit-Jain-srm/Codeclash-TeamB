# 5. AI Workflow

## Models Used

| # | Model | Task | Accuracy | Provider | Cost |
|---|-------|------|----------|----------|------|
| 1 | **cardiffnlp/twitter-roberta-base-sentiment-latest** | Sentiment (primary) | **~72.6% macro-F1** (SOTA on TweetEval) | HF Inference API | FREE |
| 2 | **j-hartmann/emotion-english-distilroberta-base** | Emotion (7-class) | **66% accuracy** (vs 14% random) | HF Inference API | FREE |
| 3 | **mistralai/mistral-7b-instruct:free** | Incident narration | N/A (generative) | OpenRouter | FREE |
| 4 | **VADER + domain crisis lexicon** | Fallback sentiment | ~80% F1 on social text | Local (offline) | FREE |

## Primary Model: twitter-roberta-base-sentiment-latest

- **Architecture**: RoBERTa-base (125M parameters)
- **Training data**: 124 million tweets (Jan 2018 - Dec 2021)
- **Fine-tuning**: TweetEval benchmark (sentiment task)
- **Classes**: positive, neutral, negative
- **Why chosen**: Specifically trained on social media — handles slang, emojis, hashtags, ALL-CAPS emphasis, sarcasm markers, informal grammar
- **Downloads**: 3 million/month (most popular social sentiment model)
- **License**: CC-BY-4.0

## AI Pipeline (per post)

```
Input: "The app is DOWN again!! Total outage, can't log in 😡"
                    │
    ┌───────────────┼───────────────┐
    ▼               │               ▼
┌────────────┐      │      ┌──────────────┐
│ Sentiment  │      │      │   Emotion    │
│ RoBERTa    │      │      │ DistilRoBERTa│
│            │      │      │              │
│ negative   │      │      │  anger       │
│ conf: 0.95 │      │      │  conf: 0.85  │
└────────────┘      │      └──────────────┘
                    ▼
           ┌──────────────┐
           │    VADER     │
           │ (always runs)│
           │              │
           │ compound: -0.84  │
           │ tokens: [outage(-3.2), DOWN(-1.8)] │
           └──────────────┘
                    │
                    ▼
Output: {
  label: "negative",       ← from RoBERTa
  confidence: 0.953,       ← from RoBERTa
  emotion: "anger",        ← from DistilRoBERTa
  emotion_confidence: 0.85,← from DistilRoBERTa
  compound: -0.84,         ← from VADER
  explanation: [           ← from VADER (explainability)
    {token: "outage", weight: -3.2},
    {token: "DOWN", weight: -1.8}
  ]
}
```

## Spike Detection Algorithm

```python
# Runs every 60 seconds via APScheduler
# Composite trigger (3 signals combined):

for each time_bucket (30-minute windows):
    trailing_window = previous 3 buckets
    avg = mean(trailing_window.negative_counts)
    std = stddev(trailing_window.negative_counts)
    
    z_score = (current.negative - avg) / std
    
    IS_SPIKE = (
        z_score >= 1.5          # Statistically anomalous
        AND current.negative >= 3   # Not noise (min volume)
        AND current.negative > avg + 1  # Meaningfully above baseline
    )
```

**Why composite?** Raw thresholds cause false positives during low traffic. Z-score alone misses slow-building crises. Combining all three gives reliable detection.

## Severity Scoring (0-100)

```
Score = Volume Factor (0-40) + Velocity Factor (0-30) + Keyword Factor (0-30)

Volume:   min(40, 40 × log1p(neg_count) / log1p(50))     ← log-scaled
Velocity: min(30, rate_of_change × 15)                    ← speed of increase  
Keyword:  min(30, crisis_terms_found × 12)                ← outage/breach/hack/etc.
```

| Score | Priority | Action |
|-------|----------|--------|
| ≥75 | P1 - Critical | Immediate response required |
| ≥50 | P2 - High | Respond within 1 hour |
| ≥30 | P3 - Medium | Monitor and plan response |
| <30 | P4 - Low | Awareness only |

## AI Narrator (triggered on spike)

```
Input: [10 most negative posts from spike window] + dominant emotion

Prompt: "Summarize these negative posts into a 2-sentence incident report.
         Include what the issue is and its likely impact."

Output: "Users are reporting that the NimbusPay app crashes during checkout 
         when applying discount codes. The issue appears to affect Android 
         users since the latest app update, with most complaints expressing 
         anger and frustration."
```

## How AI Improves Decision-Making

| Without PulseGuard | With PulseGuard |
|-------------------|-----------------|
| Read 50+ posts manually | 2-sentence AI summary |
| "Something is wrong" | "Checkout crashes on Android after v4.2 update" |
| No priority guidance | P1 Critical (score: 82) |
| Don't know urgency | Dominant emotion: ANGER → respond immediately |
| No team visibility | Shared incident board with comments |
| Hours to detect | 60 seconds (background detection) |

## Fallback Strategy

```
HF API configured?
  ├── YES → Transformer models (production quality, ~73% F1)
  └── NO  → VADER + domain lexicon (still meaningful, ~80% F1 on social text)

OpenRouter configured?
  ├── YES → LLM-generated 2-sentence summary
  └── NO  → Template: "Detected spike of N posts with [emotion] sentiment"

Supabase configured?
  ├── YES → PostgreSQL + Realtime WebSocket
  └── NO  → SQLite (file-based, zero config)
```

The system **always works**. API keys upgrade quality, but they're never required.
