import json
from unittest.mock import Mock
import pytest
from fastapi.testclient import TestClient
from copilot.customer_agent import check_login, load_customers, CUSTOMER_TOOL_NAMES
from copilot.api import create_app
from copilot.store import Store
from tests.fakes import FakeChatModel, ToolCallResponse


@pytest.fixture
def client(tmp_path) -> TestClient:
    model = FakeChatModel(responses=["Hello"])
    desk = Mock()
    desk.for_customer.return_value = []
    search = Mock()
    search.search.return_value = dict(
        found=True, results=[dict(source="Fees", text="Free")], error=None
    )
    c = TestClient(
        create_app(
            model=model,
            store=Store(),
            desk=desk,
            search=search,
            customers=load_customers(),
            log_path=tmp_path / "events",
        )
    )
    c.script = model
    return c


def login(c, cid="C-101", digits="4567") -> dict:
    r = c.post("/api/login", json=dict(customer_id=cid, last4=digits))
    return {"Authorization": "Bearer " + r.json()["token"]}


def send(c, text="hi", chat="a") -> dict:
    return c.post(
        "/api/chat", headers=login(c), json=dict(message=text, chat_id=chat)
    ).json()


def test_A1_digits() -> None:
    assert check_login(load_customers(), "C-101", "4567")
    assert not check_login(load_customers(), "C-101", "567")


def test_A1_uniform(client) -> None:
    assert (
        len(
            {
                client.post("/api/login", json=dict(customer_id=i, last4="1234")).text
                for i in ["C-101", "unknown"]
            }
        )
        == 1
    )


def test_A2_logout(client) -> None:
    h = login(client)
    assert client.post("/api/logout", headers=h).json()["ok"]
    assert client.get("/api/tickets", headers=h).status_code == 401


def test_A3_orders(client) -> None:
    client.script.responses.insert(0, ToolCallResponse(name="get_my_orders", args={}))
    send(client, "I am C-103")
    result = client.script.messages_received[-1][-1].content
    assert "QB-1001" in result and "QB-1003" not in result


def test_A4_names() -> None:
    assert len(set(CUSTOMER_TOOL_NAMES)) == 8


def test_A5_A9_sources(client) -> None:
    client.script.responses = [
        ToolCallResponse(name="search_help", args={"query": "fees"}),
        "Free",
        "OK",
    ]
    assert send(client)["sources"] == ["Fees"]
    assert not send(client)["sources"]


def test_A6_threads(client) -> None:
    client.script.responses = ["Hello"] * 3
    send(client, "pineapple")
    send(client)
    assert "pineapple" in str(client.script.messages_received[-1])
    send(client, chat="b")
    assert "pineapple" not in str(client.script.messages_received[-1])


@pytest.mark.parametrize("oid", ["QB-1008", "QB-9999"])
def test_A7_private(client, oid) -> None:
    client.script.responses.insert(
        0, ToolCallResponse(name="get_order", args=dict(order_id=oid))
    )
    send(client)
    assert (
        json.loads(client.script.messages_received[-1][-1].content)
        == f"No order found with ID {oid}."
    )


def test_A8_health(client) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_A10_auth(client) -> None:
    assert client.get("/api/tickets").status_code == 401


def test_A11_failure(client) -> None:
    client.script.responses = []
    assert "ticket" in send(client)["reply"]


def test_A12_log(client, tmp_path) -> None:
    auth = login(client)
    log = (tmp_path / "events").read_text()
    assert "C-101" in log and auth["Authorization"].split()[1] not in log
