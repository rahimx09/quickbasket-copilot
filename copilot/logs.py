"""Privacy-safe JSON Lines logging for QuickBasket support chats."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from copilot.safety import mask_pii

_GOOGLE_API_KEY_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_-])AIza[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])"
)


def _redact(value: object) -> object:
    if isinstance(value, str):
        return _GOOGLE_API_KEY_PATTERN.sub("[REDACTED]", mask_pii(value))
    if isinstance(value, dict):
        redacted: dict[str, object] = {}
        for key, nested_value in value.items():
            key_text = str(key)
            normalized_key = key_text.casefold().replace("_", "").replace("-", "")
            if (
                normalized_key.endswith("apikey")
                or normalized_key in {
                    "authorization",
                    "secret",
                    "token",
                    "accesstoken",
                    "refreshtoken",
                }
            ):
                redacted[key_text] = "[REDACTED]"
            else:
                redacted[key_text] = _redact(nested_value)
        return redacted
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    return value


def _expected_level(event: str) -> str | None:
    event_levels = {
        "message_in": "INFO",
        "message_out": "INFO",
        "tool_call": "INFO",
        "approval": "INFO",
        "guardrail_blocked": "WARNING",
        "prompt_leak_blocked": "WARNING",
        "chat_flagged": "WARNING",
        "error": "ERROR",
    }
    return event_levels.get(event)


def log_event(
    path: str | Path,
    event: str,
    level: str = "INFO",
    **fields: Any,
) -> dict[str, Any]:
    """Append one redacted event as a JSON line and return its stored object."""
    if level not in {"INFO", "WARNING", "ERROR"}:
        raise ValueError("level must be INFO, WARNING, or ERROR.")
    expected_level = _expected_level(event)
    if expected_level is not None and level != expected_level:
        raise ValueError(f"Event {event!r} must use level {expected_level}.")

    record: dict[str, Any] = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "level": level,
        "event": event,
    }
    thread_id = fields.pop("thread_id", None)
    if thread_id is not None:
        record["thread_id"] = _redact(thread_id)

    for key, value in fields.items():
        if key == "text" and isinstance(value, str):
            value = value[:200] if event == "guardrail_blocked" else value[:500]
        record[key] = _redact(value)

    log_path = Path(path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(record, ensure_ascii=False)
    with log_path.open("a", encoding="utf-8", newline="\n") as log_file:
        log_file.write(serialized + "\n")
    return record


def summarize_logs(path: str | Path) -> dict[str, int]:
    """Count the contract's events; a missing log file has all-zero counts."""
    summary = {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }
    log_path = Path(path)
    try:
        log_file = log_path.open("r", encoding="utf-8")
    except FileNotFoundError:
        return summary

    with log_file:
        for line_number, line in enumerate(log_file, start=1):
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError(
                    f"Log line {line_number} must contain a JSON object."
                )

            event = record.get("event")
            if event == "message_in":
                summary["messages_in"] += 1
            elif event == "message_out":
                summary["messages_out"] += 1
            elif event == "tool_call":
                summary["tool_calls"] += 1
                if record.get("ok") is False:
                    summary["tool_errors"] += 1
            elif event in {"guardrail_blocked", "prompt_leak_blocked"}:
                summary["blocked"] += 1
            elif event == "approval" and record.get("tool") == "issue_refund":
                if record.get("decision") in {"approve", "auto"}:
                    summary["refunds_approved"] += 1
                elif record.get("decision") == "reject":
                    summary["refunds_rejected"] += 1

            if record.get("level") == "ERROR":
                summary["errors"] += 1
    return summary
