import json
from pathlib import Path
from fastapi.testclient import TestClient
from copilot.demo import demo_app, export_help
from copilot.knowledge import build_index
from tests.fakes import FakeChatModel, fake_embeddings, memory_qdrant


def test_D1_D5_isolated_demo(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "must-not-be-used")
    client = memory_qdrant()
    embeddings = fake_embeddings()
    build_index(client, embeddings)
    path = tmp_path / "help.json"
    export_help(client, "quickbasket_help", path)
    assert len(json.loads(path.read_text(encoding="utf8"))) == 53
    with TestClient(
        demo_app(path, tmp_path, FakeChatModel(responses=["Hello"]), embeddings)
    ) as c:
        assert c.get("/api/health").json() == {"status": "ok"}
        assert c.get("/").status_code == 200
        assert c.get("/approvals").status_code == 404
        assert c.get("/web/.env").status_code == 404
        session = c.post(
            "/api/login", json=dict(customer_id="C-101", last4="4567")
        ).json()
        c.headers["Authorization"] = "Bearer " + session["token"]
        assert c.get("/api/tickets").json() == {"tickets": []}
        assert (
            c.post("/api/chat", json=dict(chat_id="one", message="Hello")).json()[
                "reply"
            ]
            == "Hello"
        )
        assert c.post("/api/logout").status_code == 200
        assert c.get("/api/tickets").status_code == 401


def test_D3_framework_discovery() -> None:
    import ast

    config = json.loads(Path("vercel.json").read_text(encoding="utf8"))
    assert config["framework"] == "fastapi"
    module = ast.parse(Path("app.py").read_text(encoding="utf-8-sig"))
    assert any(
        isinstance(node, ast.Assign) and any(
            isinstance(name, ast.Name) and name.id == "app" for name in node.targets
        ) for node in module.body
    )
