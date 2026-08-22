# 1. Problem Understanding & Product Flow

## The Problem

In today's digital-first world, a single viral negative post can escalate into a full PR crisis within hours. Existing tools either:
- Show raw mentions without context (no AI intelligence)
- Provide sentiment scores without actionable insights (no "so what?")
- Cost $50K+/year (Brandwatch, Hootsuite Enterprise)

## Our Solution: PulseGuard

An AI-driven social sentiment monitoring system that:
1. **Detects** issues early (before they go viral)
2. **Explains** what's happening (AI-generated summaries)
3. **Prioritizes** by severity and emotion (not just volume)
4. **Enables** team collaboration (comments, action notes)

## Product Flow

```
                    ┌─────────────────────┐
                    │ Configure Keywords  │ (e.g., "nimbuspay")
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │  Posts Stream In    │ (Twitter, Reddit, etc.)
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │  AI Classification  │ ← Sentiment + Emotion (parallel)
                    │  (HF Inference API) │
                    └──────────┬──────────┘
                               │
                    ┌──────────▼──────────┐
                    │  Dashboard Updates  │ (real-time via Supabase)
                    └──────────┬──────────┘
                               │
              ┌────────────────▼────────────────┐
              │  Background: Spike Detection    │ (every 60 seconds)
              │  z-score + moving avg + volume  │
              └────────────────┬────────────────┘
                               │ spike detected!
              ┌────────────────▼────────────────┐
              │  AI Narrator generates summary  │ ← "Users reporting crashes..."
              │  Severity scored (P1-P4)        │
              │  Dominant emotion identified    │
              └────────────────┬────────────────┘
                               │
              ┌────────────────▼────────────────┐
              │  Team Collaboration             │
              │  Comments + Action Notes        │
              │  Status: open → investigating   │
              │          → resolved             │
              └─────────────────────────────────┘
```

## Target Users

| User | Need | PulseGuard Solution |
|------|------|---------------------|
| Social Media Manager | "Is something blowing up?" | Real-time spike alerts + AI summary |
| Product/Engineering | "What's the technical issue?" | Topic extraction + sample posts |
| PR/Marketing | "How should we respond?" | Emotion-guided priority (anger vs fear) |
| Startup Founder | "How's my brand doing?" | Single dashboard with health metrics |

## Value Proposition

- **Speed**: Detects crises in seconds, not hours
- **Intelligence**: AI explains WHY, not just WHAT
- **Actionability**: Severity scoring + emotion context = clear response strategy
- **Collaboration**: Team can triage, comment, and track resolution
- **Cost**: $0 (all AI models are free tier)
