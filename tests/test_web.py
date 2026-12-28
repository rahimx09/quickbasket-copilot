from pathlib import Path
from unittest.mock import Mock
from fastapi.testclient import TestClient
from copilot.api import create_app
from copilot.store import Store
from copilot.tickets import TicketDesk
from tests.fakes import FakeChatModel


def test_W1_W7_customer_site(tmp_path: Path) -> None:
    c = TestClient(
        create_app(
            model=FakeChatModel(),
            store=Store(),
            desk=TicketDesk(),
            search=Mock(),
            log_path=tmp_path / "events",
        )
    )
    page = c.get("/")
    assert page.status_code == 200
    for label in (
        "Customer ID",
        "My tickets",
        "Log out",
        "New chat",
        "Talk to a person",
        "Send",
    ):
        assert label in page.text
    assert c.get("/web/chat.js").status_code == 200


def test_W8_local_only() -> None:
    js = Path("web/chat.js").read_text(encoding="utf8")
    for banned in ("https://", "GOOGLE_API_KEY", "QDRANT_API_KEY", "innerHTML"):
        assert banned not in js
    for endpoint in ("login", "logout", "tickets", "chat"):
        assert "/api/" + endpoint in js
