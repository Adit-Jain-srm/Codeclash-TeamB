# PulseGuard — Presentation Deliverables

This folder contains everything needed for the hackathon presentation.

## Contents

| File | Deliverable |
|------|-------------|
| `01-PROBLEM-STATEMENT.md` | Problem understanding & product flow |
| `02-DATABASE-SCHEMA.md` | ER diagram + table definitions |
| `03-API-DESIGN.md` | All endpoints with responsibilities |
| `04-ARCHITECTURE.md` | System architecture diagram |
| `05-AI-WORKFLOW.md` | AI model pipeline, accuracy, decisions |
| `06-DEMO-GUIDE.md` | How to run the demo |

## Quick Pitch (30 seconds)

> "PulseGuard monitors social media in real-time, uses three AI models to classify sentiment AND emotion, automatically detects negative spikes, and generates a 2-sentence incident summary using an LLM — so teams know exactly what's happening and can respond in minutes, not hours."

## Key Differentiators (vs competitors like Brandwatch @ $50K/yr)

1. **7-class emotion detection** (not just positive/negative) — anger, fear, disgust, sadness, joy, surprise, neutral
2. **AI-generated incident summaries** — LLM reads 50+ posts and writes a 2-sentence report
3. **Emotion-guided response priority** — anger = respond fast, fear = escalate to security
4. **Open-source + free AI models** — zero cost, production-grade transformers
5. **Dual fallback architecture** — always works, even offline (VADER + SQLite)
