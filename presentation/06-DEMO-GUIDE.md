# 6. Demo Guide

## Quick Start (2 commands)

### Terminal 1: Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Terminal 2: Frontend (React Dashboard)
```bash
cd frontend-v2
npm install
npm run dev
```

Open: http://localhost:5173

---

## Demo Script (for presentation)

### Step 1: Show the Empty Dashboard
- Open the app → shows "No data yet"
- Point out: clean dark UI, KPI cards, tabs

### Step 2: Simulate a Crisis
- Click **"Simulate Crisis"** button (top-right, orange)
- This calls `POST /api/ingest/mock` which generates 30+ story-driven posts:
  - Phase 1: Calm positive/neutral chatter
  - Phase 2: Sudden negative spike (simulated outage)
  - Phase 3: Recovery phase

### Step 3: Dashboard Updates
- KPI cards populate (total mentions, sentiment breakdown, open incidents)
- Sentiment trend chart shows the spike clearly (red area)
- Emotion breakdown shows anger dominating during crisis
- Topics show "outage", "crashed", "down" trending

### Step 4: Show Incidents Tab
- Switch to Incidents tab
- Show the auto-detected incident with:
  - **P1/P2 severity badge**
  - **AI-generated summary** (purple card) — "Users are reporting..."
  - **Dominant emotion** badge
  - **Topic pills** (outage, crashed, etc.)
  - **Sample posts** as evidence

### Step 5: Team Collaboration
- Add a comment: "Engineering team investigating"
- Show it appears in the incident thread

### Step 6: Live Analyzer
- Switch to Feed tab
- In the sidebar, paste: "Your app just STOLE my money! Complete fraud!!"
- Click Analyze → show:
  - Sentiment: negative (95.3%)
  - Emotion: anger (84.7%)
  - Key tokens: "STOLE" (-3.3), "fraud" (-3.4)
  - Model: hf-roberta (or vader if no API key)

### Step 7: API Demo (if time allows)
```bash
# Health check
curl http://localhost:8000/api/health

# Analyze arbitrary text
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "I love this product! Best purchase ever!"}'
```

---

## API Keys (Optional - for HF models)

Without keys: Works with VADER (still accurate for social text)
With keys: Upgrades to transformer models + emotion + AI narrator

```bash
# backend/.env
HF_API_TOKEN=hf_xxxxx          # Free at huggingface.co/settings/tokens
OPENROUTER_API_KEY=sk-or-v1-xxx  # Free at openrouter.ai/keys
```

---

## Talking Points During Demo

1. "Notice the AI detected the spike automatically — no human intervention"
2. "The AI summary tells us WHAT happened without reading 50 posts"
3. "Emotion detection shows anger — this tells the team to respond with empathy, fast"
4. "Severity score considers volume + velocity + crisis keywords — not just count"
5. "The system works without any API keys — VADER is the offline fallback"
6. "Total cost: $0. All models are free tier."
