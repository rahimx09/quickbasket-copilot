"""Offline checks for the Vercel FastAPI entrypoint and demo disclosures."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

from fastapi import FastAPI
import pytest


def test_DEP11_vercel_entrypoint_import_is_lazy(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql://demo:demo@localhost:5432/quickbasket",
    )
    monkeypatch.setenv("STAFF_API_TOKEN", "test-staff-token")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-model-key")
    monkeypatch.setenv("MODEL", "google_genai:gemini-3.1-flash-lite")

    module = importlib.import_module("app")

    assert isinstance(module.app, FastAPI)
    assert module.app.state.database_pool.closed
    assert any(route.path == "/chat" for route in module.app.routes)


def test_DEP12_demo_documentation_warns_against_real_data() -> None:
    readme = (
        Path(__file__).resolve().parents[1] / "README.md"
    ).read_text(encoding="utf-8")

    assert "not a commercial support service" in readme
    assert "Use synthetic data only." in readme
    assert "Do not enter real customer information" in readme


def test_DEP11_vercel_config_includes_runtime_assets() -> None:
    config = json.loads(
        (Path(__file__).resolve().parents[1] / "vercel.json").read_text(
            encoding="utf-8"
        )
    )

    assert config["regions"] == ["sin1"]
    assert config["functions"]["app.py"]["includeFiles"] == (
        "{data/**,frontend/**}"
    )
