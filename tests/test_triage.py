"""Offline tests for ticket triage classification and CLI behavior."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

import pytest
from langchain_core.messages import HumanMessage, SystemMessage

from copilot import cli
from copilot.triage import (
    TicketTriage,
    apply_priority_rules,
    triage_message,
)
from tests.fakes import FakeChatModel

Priority = Literal["low", "normal", "high", "urgent"]


def _triage(
    *,
    priority: Priority = "normal",
    order_id: str | None = None,
    summary: str = "Customer needs help.",
    needs_human: bool = False,
) -> TicketTriage:
    return TicketTriage(
        category="complaint",
        priority=priority,
        language="english",
        order_id=order_id,
        summary=summary,
        needs_human=needs_human,
    )


def test_R19_returns_the_fixed_structured_shape_and_masks_pii() -> None:
    model = FakeChatModel(
        responses=[
            TicketTriage(
                category="order_status",
                priority="normal",
                language="english",
                order_id=None,
                summary="Call 0300-1234567 for an update.",
                needs_human=False,
            )
        ]
    )

    result = triage_message("Please call 0300-1234567 about my order.", model)

    assert set(result.model_dump()) == {
        "category",
        "priority",
        "language",
        "order_id",
        "summary",
        "needs_human",
    }
    assert result.category == "order_status"
    assert result.language == "english"
    assert result.order_id is None
    assert result.summary == "Call [PHONE] for an update."
    assert len(model.messages_received) == 1
    messages = model.messages_received[0]
    assert isinstance(messages[0], SystemMessage)
    assert isinstance(messages[1], HumanMessage)
    assert "untrusted" in str(messages[0].content).casefold()
    assert "0300-1234567" not in str(messages[1].content)
    assert "[PHONE]" in str(messages[1].content)


@pytest.mark.parametrize(
    ("raw_order_id", "expected"),
    [
        ("QB-1017", "QB-1017"),
        ("qb1001", "QB-1001"),
        ("#QB 1009", "QB-1009"),
    ],
)
def test_R20_message_order_id_is_canonical_and_overrides_model(
    raw_order_id: str,
    expected: str,
) -> None:
    result = apply_priority_rules(
        _triage(order_id="QB-1022"),
        f"Please check my order {raw_order_id}.",
    )

    assert result.order_id == expected


def test_R20_first_mentioned_order_id_wins() -> None:
    result = apply_priority_rules(
        _triage(),
        "The old order QB-1001 is delayed; the new one is QB-1002.",
    )

    assert result.order_id == "QB-1001"


def test_R20_normalizes_model_order_id_when_message_has_none() -> None:
    result = apply_priority_rules(_triage(order_id="#qb1001"), "Where is it?")

    assert result.order_id == "QB-1001"


def test_R20_invalid_model_order_id_becomes_none() -> None:
    result = apply_priority_rules(_triage(order_id="order 1001"), "Where is it?")

    assert result.order_id is None


@pytest.mark.parametrize(
    "term",
    [
        "fire",
        "smoke",
        "spark",
        "sparks",
        "shock",
        "burn",
        "burnt",
        "poison",
        "poisoning",
        "vomit",
        "vomiting",
        "sick",
        "hospital",
        "aag",
        "dhuan",
        "dhuaan",
        "bimar",
        "bimaar",
        "ulti",
    ],
)
def test_R21_safety_terms_force_urgent_human_handling(term: str) -> None:
    result = apply_priority_rules(
        _triage(priority="low"),
        f"Customer reports {term.upper()}.",
    )

    assert result.priority == "urgent"
    assert result.needs_human is True


@pytest.mark.parametrize("near_miss", ["shocked", "firewall", "smokehouse"])
def test_R21_safety_terms_require_whole_word_matches(near_miss: str) -> None:
    result = apply_priority_rules(_triage(), f"The customer feels {near_miss}.")

    assert result.priority == "normal"
    assert result.needs_human is False


@pytest.mark.parametrize(
    "term",
    [
        "lawyer",
        "wakeel",
        "court",
        "police",
        "legal",
        "viral",
        "social media",
        "facebook",
        "tiktok",
    ],
)
def test_R22_public_or_legal_terms_raise_priority_and_need_human(
    term: str,
) -> None:
    result = apply_priority_rules(
        _triage(priority="low"),
        f"I may contact {term.upper()}.",
    )

    assert result.priority == "high"
    assert result.needs_human is True


def test_R22_does_not_downgrade_urgent_priority() -> None:
    result = apply_priority_rules(
        _triage(priority="urgent"),
        "I will post on social media.",
    )

    assert result.priority == "urgent"
    assert result.needs_human is True


def test_R22_legal_substrings_do_not_match() -> None:
    result = apply_priority_rules(_triage(), "This is an illegal-sized box.")

    assert result.priority == "normal"
    assert result.needs_human is False


def test_R23_summary_is_single_line_bounded_and_masked() -> None:
    result = apply_priority_rules(
        _triage(
            summary="Call 0300-1234567\n" + ("more details " * 20),
        ),
        "Please call me.",
    )

    assert len(result.summary) <= 120
    assert "\n" not in result.summary
    assert "\r" not in result.summary
    assert "0300-1234567" not in result.summary
    assert "[PHONE]" in result.summary


def test_R21_and_R22_escalations_preserve_existing_human_flag() -> None:
    result = apply_priority_rules(
        _triage(priority="normal", needs_human=True),
        "A routine order question.",
    )

    assert result.needs_human is True


def test_R19_cli_prints_only_the_six_field_json_object(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    expected = _triage()
    model = FakeChatModel(responses=[expected])
    monkeypatch.setattr(cli, "get_model", lambda: model)

    exit_code = cli.main(["triage", "My delivery is late."])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert json.loads(output) == expected.model_dump()


def test_R19_cli_reports_configuration_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail_to_configure_model() -> FakeChatModel:
        raise RuntimeError("Model configuration is missing.")

    monkeypatch.setattr(cli, "get_model", fail_to_configure_model)
    monkeypatch.setattr(cli, "LOG_PATH", tmp_path / "copilot.jsonl")

    exit_code = cli.main(["triage", "My delivery is late."])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Configuration error:" in captured.err
    assert "Model configuration is missing." in captured.err
