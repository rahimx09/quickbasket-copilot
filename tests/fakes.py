"""Scripted LangChain chat model for deterministic offline tests."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from pydantic import BaseModel, Field

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models import BaseChatModel, LanguageModelInput
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.prompt_values import PromptValue
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_core.tools import BaseTool
from langchain_core.messages.utils import convert_to_messages


class ToolCallResponse(BaseModel):
    """One scripted tool call returned by :class:`FakeChatModel`."""

    name: str
    args: dict[str, object]
    id: str = "call_1"


class FakeChatModel(BaseChatModel):
    """A tool-bindable fake model that returns scripts and records its inputs."""

    responses: list[object] = Field(default_factory=list)
    messages_received: list[list[BaseMessage]] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "quickbasket_fake_chat_model"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Callable[..., Any] | BaseTool],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> Runnable[LanguageModelInput, AIMessage]:
        """Bind the tool definitions; scripted responses provide the tool calls."""
        return self.bind(tools=tools, tool_choice=tool_choice, **kwargs)

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        del stop, run_manager, kwargs
        self.messages_received.append(list(messages))
        response = self._next_response()
        if isinstance(response, str):
            message = AIMessage(content=response)
        elif isinstance(response, AIMessage):
            message = response
        elif isinstance(response, ToolCallResponse):
            message = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": response.name,
                        "args": response.args,
                        "id": response.id,
                    }
                ],
            )
        else:
            raise TypeError(
                "A regular fake-model response must be text, AIMessage, "
                "or ToolCallResponse."
            )
        return ChatResult(generations=[ChatGeneration(message=message)])

    def with_structured_output(
        self,
        schema: dict[str, Any] | type,
        *,
        include_raw: bool = False,
        **kwargs: Any,
    ) -> Runnable[LanguageModelInput, BaseModel | dict[str, Any]]:
        """Return a runnable that validates a scripted structured response."""
        del kwargs
        if include_raw:
            raise NotImplementedError(
                "FakeChatModel structured output does not support include_raw."
            )

        def parse_response(
            model_input: LanguageModelInput,
        ) -> BaseModel | dict[str, Any]:
            self.messages_received.append(self._messages_for_input(model_input))
            response = self._next_response()
            if isinstance(response, BaseModel):
                if isinstance(schema, type) and issubclass(schema, BaseModel):
                    return schema.model_validate(response.model_dump())
                return response
            if isinstance(response, dict):
                if isinstance(schema, type) and issubclass(schema, BaseModel):
                    return schema.model_validate(response)
                return response
            raise TypeError(
                "A structured fake-model response must be a Pydantic model "
                "or a dictionary."
            )

        return RunnableLambda(parse_response)

    def _next_response(self) -> object:
        if not self.responses:
            raise RuntimeError("FakeChatModel has no scripted responses left.")
        return self.responses.pop(0)

    @staticmethod
    def _messages_for_input(model_input: LanguageModelInput) -> list[BaseMessage]:
        if isinstance(model_input, PromptValue):
            return model_input.to_messages()
        if isinstance(model_input, BaseMessage):
            return [model_input]
        if isinstance(model_input, str):
            return [HumanMessage(content=model_input)]
        return convert_to_messages(model_input)


def fake_embeddings() -> object:
    from langchain_core.embeddings import DeterministicFakeEmbedding
    return DeterministicFakeEmbedding(size=64)


def memory_qdrant() -> object:
    from qdrant_client import QdrantClient
    return QdrantClient(":memory:")
