"""
Vercel Serverless Function: PulseGuard API
"""
import sys
import os

# On Vercel, files are in /var/task/
# Add backend to path so imports resolve
backend_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if os.path.exists(backend_path):
    sys.path.insert(0, backend_path)
else:
    # Fallback: Vercel may flatten the structure
    sys.path.insert(0, os.path.join("/var/task", "backend"))

# Set env to signal we're on Vercel (for SQLite /tmp path)
os.environ.setdefault("VERCEL", "1")

from main import app  # noqa: E402
