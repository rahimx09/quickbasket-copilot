"""Vercel FastAPI entrypoint for the two isolated projects."""
import os

if os.getenv("QUICKBASKET_DEMO") == "1":
    from copilot.demo import demo_app as create_app
else:
    from copilot.api import create_staff_app as create_app

app = create_app()
