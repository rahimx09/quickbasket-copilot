"""Privacy-safe JSON Lines logging for QuickBasket support chats."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

from copilot.safety import mask_pii

_GOOGLE_API_KEY_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_-])AIza[A-Za-z0-9_-]{20,}(?![A-Za-z0-9_-])"
)
_SECRET_ENV_NAMES = (
    "GOOGLE_API_KEY",
    "QDRANT_API_KEY",
    "LANGSMITH_API_KEY",
    "STAFF_API_TOKEN",
    "STAFF_LOGIN_PASSWORD",
    "DATABASE_URL",
    "DATABASE_URL_UNPOOLED",
)


def _redact_configured_secrets(value: str) -> str:
    for name in _SECRET_ENV_NAMES:
        secret = os.environ.get(name, "")
        if secret:
            value = value.replace(secret, "[REDACTED]")
    return value


@runtime_checkable
class EventSink(Protocol):
    def write(
        self,
        event: str,
        level: str = "INFO",
        **fields: Any,
    ) -> dict[str, Any]: ...

    def summarize(self) -> dict[str, int]: ...


class LocalEventSink:
    def __init__(self, path: str | Path) -> None:
        self._path = path

    def write(
        self,
        event: str,
        level: str = "INFO",
        **fields: Any,
    ) -> dict[str, Any]:
        return log_event(self._path, event, level, **fields)

    def summarize(self) -> dict[str, int]:
        return summarize_logs(self._path)


def _redact(value: object) -> object:
    if isinstance(value, str):
        redacted = _redact_configured_secrets(value)
        redacted = mask_pii(redacted)
        return _GOOGLE_API_KEY_PATTERN.sub("[REDACTED]", redacted)
    if isinstance(value, dict):
        redacted: dict[str, object] = {}
        for key, nested_value in value.items():
            key_text = str(key)
            normalized_key = key_text.casefold().replace("_", "").replace("-", "")
            if (
                normalized_key == "authorization"
                or normalized_key.endswith(
                    (
                        "apikey",
                        "token",
                        "password",
                        "passwd",
                        "credential",
                        "credentials",
                        "secret",
                    )
                )
            ):
                redacted[key_text] = "[REDACTED]"
            else:
                redacted[key_text] = _redact(nested_value)
        return redacted
    if isinstance(value, (list, tuple)):
        return [_redact(item) for item in value]
    return value


def redact_value(value: object) -> object:
    """Redact PII and secret-shaped values before non-log durable storage."""
    return _redact(value)


def redact_text(value: str) -> str:
    redacted = _redact(value)
    if not isinstance(redacted, str):
        raise RuntimeError("Text redaction returned a non-text value.")
    return redacted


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
    record = build_event_record(event, level, **fields)
    append_event_record(path, record)
    return record


def build_event_record(
    event: str,
    level: str = "INFO",
    **fields: Any,
) -> dict[str, Any]:
    """Validate an event and return its recursively redacted record."""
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

    return record


def append_event_record(path: str | Path, record: Mapping[str, Any]) -> None:
    log_path = Path(path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(record, ensure_ascii=False)
    with log_path.open("a", encoding="utf-8", newline="\n") as log_file:
        log_file.write(serialized + "\n")


def summarize_logs(path: str | Path) -> dict[str, int]:
    """Count the contract's events; a missing log file has all-zero counts."""
    log_path = Path(path)
    try:
        log_file = log_path.open("r", encoding="utf-8")
    except FileNotFoundError:
        return _empty_summary()

    with log_file:
        def records() -> Iterator[dict[str, Any]]:
            for line_number, line in enumerate(log_file, start=1):
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError(
                        f"Log line {line_number} must contain a JSON object."
                    )
                yield record

        return summarize_records(records())


def _empty_summary() -> dict[str, int]:
    return {
        "messages_in": 0,
        "messages_out": 0,
        "tool_calls": 0,
        "tool_errors": 0,
        "blocked": 0,
        "refunds_approved": 0,
        "refunds_rejected": 0,
        "errors": 0,
    }


def summarize_records(records: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Count sanitized event records using the existing summary contract."""
    summary = _empty_summary()
    for record in records:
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
