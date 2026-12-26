"""Tests for the offline tracing contract."""

from __future__ import annotations

import os

from copilot.agent import thread_config


def test_LS1_pytest_disables_langsmith_tracing() -> None:
    assert os.environ["LANGSMITH_TRACING"].casefold() == "false"


def test_LS9_thread_id_is_used_for_checkpoint_and_trace_metadata() -> None:
    thread_id = "synthetic-conversation-1"

    assert thread_config(thread_id) == {
        "configurable": {"thread_id": thread_id},
        "metadata": {"thread_id": thread_id},
    }
