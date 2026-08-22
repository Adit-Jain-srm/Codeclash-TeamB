# AI Workflow - PulseGuard

## Overview

PulseGuard uses a **multi-model AI pipeline** that orchestrates three different AI systems for comprehensive sentiment intelligence:

```
Post Text
    │
    ├──▶ [Model 1] Sentiment Classification (HF Inference API)
    │         cardiffnlp/twitter-roberta-base-sentiment-latest
    │         Output: positive / neutral / negative + confidence
    │
    ├──▶ [Model 2] Emotion Detection (HF Inference API)
    │         j-hartmann/emotion-english-distilroberta-base
    │         Output: anger/disgust/fear/joy/neutral/sadness/surprise + confidence
    │
    ├──▶ [Model 3] VADER + Domain Lexicon (local fallback)
    │         Output: compound score + token explanations
    │
    └──▶ [Model 4] Incident Narrator (OpenRouter - Mistral-7B)
              Triggered only on spike detection
              Input: cluster of negative posts + emotion distribution
              Output: 2-sentence human-readable summary
```

## Model Details

### 1. Sentiment Analysis - twitter-roberta-base-sentiment-latest

- **Provider**: Hugging Face Inference API (free tier)
- **Architecture**: RoBERTa-base fine-tuned on 124M tweets (2018-2021)
- **Classes**: positive, neutral, negative
- **Why this model**: Trained specifically on social media text. Handles slang, emojis, hashtags, informal language.
- **Accuracy**: State-of-the-art on TweetEval benchmark.

### 2. Emotion Detection - emotion-english-distilroberta-base

- **Provider**: Hugging Face Inference API (free tier)
- **Architecture**: DistilRoBERTa fine-tuned on 6 emotion datasets
- **Classes**: anger, disgust, fear, joy, neutral, sadness, surprise (Ekman's 6 + neutral)
- **Why this model**: Provides actionable emotional context beyond simple sentiment:
  - **Anger** → Customers frustrated, respond quickly with empathy
  - **Fear** → Security/trust concern, escalate to engineering
  - **Sadness** → Disappointment, product didn't meet expectations
  - **Disgust** → Strong rejection, potential churn risk
  - **Surprise** → Unexpected change, may need communication

### 3. VADER + Domain Crisis Lexicon (Fallback)

- **Provider**: Local (no API needed)
- **Architecture**: Rule-based + pre-trained lexicon
- **Enhancements**: 30+ domain-specific crisis words added (outage=-3.2, breach=-3.5, etc.)
- **Why**: Ensures the system ALWAYS works, even without internet or API keys
- **Bonus**: Provides token-level explanations for every classification

### 4. AI Incident Narrator - Mistral-7B-Instruct

- **Provider**: OpenRouter (free tier, 40 req/min)
- **Model**: mistralai/mistral-7b-instruct:free
- **Purpose**: When a negative spike is detected, generates a human-readable 2-sentence summary
- **Input**: Up to 10 sample negative posts + dominant emotion
- **Output**: Actionable incident report (e.g., "Users on Android are reporting crashes when applying discount codes at checkout.")

## Spike Detection Algorithm

```python
# Composite trigger (not just raw threshold):
is_spike = (
    z_score >= 1.5                    # Statistically anomalous
    AND negative_count >= 3           # Minimum volume (avoid noise)
    AND negative_count > avg + 1      # Meaningfully above baseline
)

# Where:
#   z_score = (current - trailing_avg) / trailing_std
#   trailing window = previous 3 time buckets
#   bucket size = 30 minutes
```

## Severity Scoring (0-100)

Three weighted factors:

| Factor | Weight | Logic |
|--------|--------|-------|
| Volume | 0-40 | `log1p(neg_count) / log1p(50) * 40` (log-scaled) |
| Velocity | 0-30 | `rate_of_change * 15` (how fast it's growing) |
| Keywords | 0-30 | `crisis_terms_found * 12` (outage, breach, etc.) |

Priority mapping: P1 (≥75) → P2 (≥50) → P3 (≥30) → P4 (<30)

## How AI Improves Decision-Making

1. **Speed**: Classifies hundreds of posts in seconds vs. hours of manual reading
2. **Emotion context**: Tells teams WHY people are upset (anger vs. fear vs. sadness)
3. **Incident summaries**: 2-sentence AI report replaces reading 50+ posts
4. **Prioritization**: Severity scoring ranks incidents by actual urgency
5. **Explainability**: Token-level contributions show exactly what drove each classification
6. **Proactive alerting**: Background detection catches spikes before they become crises

## Fallback Strategy

```
HF API available? ──yes──▶ Use transformer models (production quality)
        │
       no
        │
        ▼
VADER + domain lexicon (still meaningful AI, handles social text well)
```

The system degrades gracefully. It NEVER fails to classify — it just uses a simpler model.
