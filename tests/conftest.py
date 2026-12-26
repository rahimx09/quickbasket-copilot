"""Shared pytest settings that keep tests offline."""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def disable_langsmith_tracing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent local dotenv settings from sending automated test traces."""
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
