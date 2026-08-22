"""
Vercel Serverless Function: PulseGuard API
Routes all /api/* requests to the FastAPI app.
"""
import sys
import os

# Add backend to path so imports resolve
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))
os.chdir(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend"))

from main import app
