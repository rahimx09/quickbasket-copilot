"""Offline contract checks for the dependency-free browser frontend."""

from __future__ import annotations

from pathlib import Path
import re

from fastapi.testclient import TestClient

from copilot.api import create_app
from tests.fakes import FakeChatModel

_FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


def test_UI1_frontend_is_served_and_uses_same_origin_api(
    tmp_path: Path,
) -> None:
    client = TestClient(
        create_app(
            model=FakeChatModel(responses=["Checked reply."]),
            log_path=tmp_path / "copilot.jsonl",
            staff_token="test-staff-token",
            staff_login_password="test-staff-login-password",
            allowed_origins=[],
        )
    )

    page = client.get("/")
    script = client.get("/assets/app.js")
    styles = client.get("/assets/styles.css")

    assert page.status_code == script.status_code == styles.status_code == 200
    assert "/assets/app.js" in page.text
    assert "/assets/styles.css" in page.text
    assert 'fetch(path' in script.text
    assert not re.search(r'(?:src|href)=["\']https?://', page.text)


def test_UI2_customer_view_hides_staff_approval_detail() -> None:
    script = (_FRONTEND_DIR / "app.js").read_text(encoding="utf-8")

    assert "Your request is waiting for review by our support team." in script
    assert 'appendMessage("assistant", result.reply)' in script
    assert "appendMessage(\"assistant\", result.pending_approvals" not in script


def test_UI8_frontend_assets_use_safe_same_origin_patterns() -> None:
    html = (_FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
    script = (_FRONTEND_DIR / "app.js").read_text(encoding="utf-8")
    styles = (_FRONTEND_DIR / "styles.css").read_text(encoding="utf-8")

    assert ".textContent" in script
    assert ".replaceChildren(" in script
    assert "innerHTML" not in script
    assert "localStorage" not in script
    assert "sessionStorage" not in script
    assert "STAFF_API_TOKEN" not in html + script + styles
    assert "GOOGLE_API_KEY" not in html + script + styles
    assert "Authorization" not in script


def test_UI9_frontend_has_explicit_recoverable_states() -> None:
    script = (_FRONTEND_DIR / "app.js").read_text(encoding="utf-8")
    html = (_FRONTEND_DIR / "index.html").read_text(encoding="utf-8")

    assert "Sending your message..." in script
    assert "There are no pending approvals." in script
    assert "Your staff session expired. Please sign in again." in script
    assert "role=\"status\"" in html
    assert "role=\"alert\"" in html


def test_UI10_frontend_exposes_labeled_keyboard_accessible_controls() -> None:
    html = (_FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
    styles = (_FRONTEND_DIR / "styles.css").read_text(encoding="utf-8")

    assert 'aria-label="Support views"' in html
    assert 'aria-live="polite"' in html
    assert 'for="chat-message"' in html
    assert 'for="staff-password"' in html
    assert ":focus-visible" in styles
    assert "@media (max-width: 640px)" in styles
