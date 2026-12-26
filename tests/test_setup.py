"""Setup tests that run without a real model, key, or network."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from langchain.agents import create_agent
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_core.tools import tool

from copilot import config
from tests.fakes import FakeChatModel, ToolCallResponse


class SampleStructuredOutput(BaseModel):
    """Small schema used to verify the fake model's structured-output path."""

    label: str


def test_S7_data_files_load_with_expected_counts() -> None:
    data_dir = Path(__file__).resolve().parents[1] / "data"
    orders = json.loads((data_dir / "orders.json").read_text(encoding="utf-8"))
    products = json.loads((data_dir / "products.json").read_text(encoding="utf-8"))

    assert isinstance(orders, list)
    assert isinstance(products, list)
    assert len(orders) == 25
    assert len(products) == 20


def test_S6_fake_model_calls_a_tool_inside_agent() -> None:
    @tool
    def lookup_item(item: str) -> str:
        """Return a deterministic result for the requested test item."""
        return f"found:{item}"

    model = FakeChatModel(
        responses=[
            ToolCallResponse(name="lookup_item", args={"item": "milk"}),
            "The item lookup succeeded.",
        ]
    )
    agent = create_agent(model, [lookup_item])

    result = agent.invoke({"messages": [HumanMessage(content="Find milk.")]})
    messages = result["messages"]

    assert len(model.messages_received) == 2
    assert any(
        isinstance(message, ToolMessage) and message.content == "found:milk"
        for message in messages
    )
    assert any(
        isinstance(message, ToolMessage)
        for message in model.messages_received[1]
    )
    assert messages[-1].content == "The item lookup succeeded."


def test_S3_settings_are_read_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.setenv("STORE_TODAY", "2026-12-20")
    monkeypatch.setenv("MODEL", "google_genai:unit-test-model")
    monkeypatch.setenv("REQUESTS_PER_MINUTE", "7")

    assert config.store_today() == "2026-12-20"

    observed: dict[str, object] = {}
    fake_model = FakeChatModel()

    def fake_init_chat_model(model_name: str, **kwargs: Any) -> FakeChatModel:
        observed["model"] = model_name
        observed.update(kwargs)
        return fake_model

    monkeypatch.setenv("GOOGLE_API_KEY", "not-a-real-test-key")
    monkeypatch.setattr(config, "init_chat_model", fake_init_chat_model)
    assert config.get_model() is fake_model
    assert observed["model"] == "google_genai:unit-test-model"
    assert observed["retries"] == 2
    assert isinstance(observed["rate_limiter"], InMemoryRateLimiter)
    assert observed["timeout"] == config.DEFAULT_MODEL_TIMEOUT_SECONDS
    assert "temperature" not in observed


@pytest.mark.parametrize(
    ("missing_setting", "present_setting"),
    [
        ("GOOGLE_API_KEY", "MODEL"),
        ("MODEL", "GOOGLE_API_KEY"),
    ],
)
def test_S4_missing_model_configuration_has_clear_error(
    monkeypatch: pytest.MonkeyPatch,
    missing_setting: str,
    present_setting: str,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.delenv(missing_setting, raising=False)
    monkeypatch.setenv(present_setting, "configured")

    with pytest.raises(RuntimeError, match=missing_setting):
        config.get_model()


def test_S4_invalid_request_rate_has_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.setenv("MODEL", "google_genai:unit-test-model")
    monkeypatch.setenv("GOOGLE_API_KEY", "not-a-real-test-key")
    monkeypatch.setenv("REQUESTS_PER_MINUTE", "0")

    with pytest.raises(ValueError, match="REQUESTS_PER_MINUTE"):
        config.get_model()


def test_S6_fake_model_records_messages_and_scripts_text() -> None:
    model = FakeChatModel(responses=["scripted reply"])

    response = model.invoke([HumanMessage(content="hello")])

    assert response.content == "scripted reply"
    assert model.messages_received == [[HumanMessage(content="hello")]]


def test_S6_fake_model_supports_scripted_structured_output() -> None:
    model = FakeChatModel(responses=[{"label": "support"}])
    structured_model = model.with_structured_output(SampleStructuredOutput)

    result = structured_model.invoke([HumanMessage(content="Classify this.")])

    assert result == SampleStructuredOutput(label="support")
    assert model.messages_received == [
        [HumanMessage(content="Classify this.")]
    ]


def test_S5_manual_check_prints_only_reply_text(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    model = FakeChatModel(
        responses=[
            AIMessage(
                content=[
                    {
                        "type": "text",
                        "text": "Hello from the fake model.",
                        "extras": {"signature": "not-a-secret-test-value"},
                    }
                ]
            )
        ]
    )
    monkeypatch.setattr(config, "get_model", lambda: model)

    assert config.main() == 0
    assert capsys.readouterr().out == "Hello from the fake model.\n"


def test_S5_missing_model_configuration_prints_a_clear_error(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def missing_configuration() -> FakeChatModel:
        raise RuntimeError("GOOGLE_API_KEY is missing.")

    monkeypatch.setattr(config, "get_model", missing_configuration)

    assert config.main() == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "Configuration error: GOOGLE_API_KEY is missing.\n"
    )
