"""Offline acceptance tests for privacy-safe JSONL events and summaries."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from copilot.logs import log_event, summarize_logs


def _read_events(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


def test_L1_and_L2_events_are_jsonl_with_chat_thread_id(
    tmp_path: Path,
) -> None:
    path = tmp_path / "nested" / "copilot.jsonl"

    first = log_event(
        path,
        "message_in",
        thread_id="chat-123",
        text="Where is QB-1001?",
        chars=18,
    )
    second = log_event(
        path,
        "message_out",
        thread_id="chat-123",
        text="Your order is delivered.",
    )

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert all(isinstance(json.loads(line), dict) for line in lines)
    for event in (first, second):
        assert {"time", "level", "event", "thread_id"} <= event.keys()
        assert event["level"] == "INFO"
        assert event["thread_id"] == "chat-123"
        assert "T" in event["time"]


def test_L3_event_names_and_levels_match_contract(tmp_path: Path) -> None:
    expected = {
        "message_in": ("INFO", {"text": "Question.", "chars": 9}),
        "message_out": ("INFO", {"text": "Answer."}),
        "tool_call": (
            "INFO",
            {"tool": "get_order", "args": {}, "ok": True, "ms": 1},
        ),
        "approval": (
            "INFO",
            {
                "tool": "issue_refund",
                "decision": "reject",
                "reason": "Not eligible",
            },
        ),
        "guardrail_blocked": (
            "WARNING",
            {"rule": "jailbreak", "text": "blocked"},
        ),
        "prompt_leak_blocked": ("WARNING", {}),
        "chat_flagged": ("WARNING", {"ticket_id": "T-0001"}),
        "error": ("ERROR", {"where": "agent", "error": "RuntimeError"}),
    }
    path = tmp_path / "events.jsonl"

    for event_name, (level, fields) in expected.items():
        log_event(path, event_name, level, thread_id="l3-thread", **fields)

    actual = _read_events(path)
    assert len(actual) == len(expected)
    for event in actual:
        level, fields = expected[event["event"]]
        assert event["level"] == level
        assert set(fields) <= event.keys()


def test_L4_recursive_redaction_provider_key_omission_and_limits(
    tmp_path: Path,
) -> None:
    path = tmp_path / "private.jsonl"
    long_message = "x" * 510 + " 0300-1234567"
    log_event(
        path,
        "message_in",
        thread_id="privacy-thread",
        text=long_message,
        chars=len(long_message),
        context={
            "nested": [
                "Call 0300-1234567",
                {"note": "buyer@example.com", "card": "4111111111111111"},
            ],
            "GOOGLE_API_KEY": "synthetic-provider-key",
            "message": "Provider key AIzaSy1234567890123456789012345678901 in text.",
        },
    )
    log_event(
        path,
        "message_out",
        thread_id="privacy-thread",
        text="y" * 510,
    )
    log_event(
        path,
        "guardrail_blocked",
        level="WARNING",
        thread_id="privacy-thread",
        rule="jailbreak",
        text="z" * 210,
    )

    events = _read_events(path)
    assert len(events[0]["text"]) == 500
    assert events[0]["chars"] == len(long_message)
    assert events[1]["text"] == "y" * 500
    assert len(events[2]["text"]) == 200
    assert events[0]["context"]["nested"][0] == "Call [PHONE]"
    assert events[0]["context"]["nested"][1] == {
        "note": "[EMAIL]",
        "card": "[CARD]",
    }
    assert events[0]["context"]["message"] == "Provider key [REDACTED] in text."
    assert "synthetic-provider-key" not in path.read_text(encoding="utf-8")
    assert "AIzaSy1234567890123456789012345678901" not in path.read_text(
        encoding="utf-8"
    )
    assert "0300-1234567" not in path.read_text(encoding="utf-8")


def test_L5_tool_event_has_masked_args_result_and_duration(
    tmp_path: Path,
) -> None:
    path = tmp_path / "tool.jsonl"

    event = log_event(
        path,
        "tool_call",
        thread_id="tool-thread",
        tool="create_ticket",
        args={"summary": "Call 0300-1234567"},
        ok=False,
        ms=12,
    )

    assert event["tool"] == "create_ticket"
    assert event["args"] == {"summary": "Call [PHONE]"}
    assert event["ok"] is False
    assert event["ms"] == 12


def test_L4_configured_credentials_are_redacted_from_text(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    staff_token = "synthetic-staff-token"
    database_url = "postgresql://demo:synthetic-password@db.example/app"
    monkeypatch.setenv("STAFF_API_TOKEN", staff_token)
    monkeypatch.setenv("DATABASE_URL", database_url)

    event = log_event(
        tmp_path / "configured-secrets.jsonl",
        "message_in",
        text=f"Credentials: {staff_token}; database: {database_url}",
    )

    assert staff_token not in json.dumps(event)
    assert database_url not in json.dumps(event)
    assert event["text"] == (
        "Credentials: [REDACTED]; database: [REDACTED]"
    )


def test_L7_summary_counts_fixture_events_and_has_exact_keys(
    tmp_path: Path,
) -> None:
    path = tmp_path / "fixture.jsonl"
    fixture = [
        ("message_in", "INFO", {}),
        ("message_in", "INFO", {}),
        ("message_out", "INFO", {}),
        ("tool_call", "INFO", {"tool": "get_order", "ok": True}),
        ("tool_call", "INFO", {"tool": "find_products", "ok": False}),
        ("tool_call", "INFO", {"tool": "create_ticket", "ok": True}),
        ("guardrail_blocked", "WARNING", {}),
        ("prompt_leak_blocked", "WARNING", {}),
        (
            "approval",
            "INFO",
            {"tool": "issue_refund", "decision": "approve", "reason": "Ok"},
        ),
        (
            "approval",
            "INFO",
            {"tool": "issue_refund", "decision": "reject", "reason": "No"},
        ),
        ("error", "ERROR", {"where": "agent", "error": "RuntimeError"}),
    ]
    for event_name, level, fields in fixture:
        log_event(path, event_name, level, **fields)

    summary = summarize_logs(path)

    assert list(summary) == [
        "messages_in",
        "messages_out",
        "tool_calls",
        "tool_errors",
        "blocked",
        "refunds_approved",
        "refunds_rejected",
        "errors",
    ]
    assert list(summary.values()) == [2, 1, 3, 1, 2, 1, 1, 1]


def test_L7_missing_file_returns_zero_counts(tmp_path: Path) -> None:
    summary = summarize_logs(tmp_path / "missing.jsonl")

    assert summary == {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }


def test_L7_malformed_existing_log_is_not_silently_ignored(
    tmp_path: Path,
) -> None:
    path = tmp_path / "malformed.jsonl"
    path.write_text("{not-json}\n", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        summarize_logs(path)


def test_L8_cli_prints_summary_and_last_requested_lines(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    from copilot import cli

    path = tmp_path / "copilot.jsonl"
    monkeypatch.setattr(cli, "LOG_PATH", path)
    log_event(path, "message_in", text="First.")
    log_event(path, "message_out", text="Second.")
    monkeypatch.setattr("sys.argv", ["copilot", "logs"])

    assert cli.main() == 0
    summary_output = capsys.readouterr().out
    assert '"messages_in": 1' in summary_output
    assert '"messages_out": 1' in summary_output

    monkeypatch.setattr("sys.argv", ["copilot", "logs", "--last", "1"])
    assert cli.main() == 0
    recent_output = capsys.readouterr().out
    assert "message_out" in recent_output
    assert "message_in" not in recent_output
