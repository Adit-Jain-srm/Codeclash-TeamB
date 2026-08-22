#!/usr/bin/env bash
# One-command launcher for PulseGuard - AI Social Sentiment Monitor.
set -e
cd "$(dirname "$0")/backend"

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment…"
  python3 -m venv .venv
fi

echo "Installing dependencies…"
./.venv/bin/pip install --quiet --upgrade pip
./.venv/bin/pip install --quiet -r requirements.txt

echo ""
echo "  PulseGuard is starting…"
echo "  Open http://localhost:8000 in your browser."
echo "  Click 'Simulate Live Stream' to see the AI crisis-detection demo."
echo ""
exec ./.venv/bin/python -m uvicorn main:app --host 0.0.0.0 --port 8000
