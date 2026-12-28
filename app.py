"""Vercel entrypoint. Only the separate customer project sets the demo flag."""
import os

if os.getenv("QUICKBASKET_DEMO") == "1":
    from copilot.demo import demo_app

    app = demo_app()
else:
    from copilot.api import create_staff_app

    app = create_staff_app()
