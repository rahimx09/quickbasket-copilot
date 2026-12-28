"""Vercel FastAPI entrypoint."""

from copilot.api import create_staff_app

app = create_staff_app()
