"""HTTP API for guarded QuickBasket chat and authenticated staff operations."""

from __future__ import annotations

import os
import secrets
from pathlib import Path
from threading import Lock
from typing import Any, Literal, Sequence

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel, UUID4, field_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

from copilot.agent import build_agent
from copilot.config import get_model
from copilot.logs import log_event, summarize_logs
from copilot.safety import mask_pii
from copilot.store import Store

_DEFAULT_LOG_PATH = Path("logs/copilot.jsonl")


class ChatRequest(BaseModel):
    """Public request to send one message on a UUIDv4 conversation thread."""

    thread_id: UUID4
    message: str


class StaffDecision(BaseModel):
    """One staff decision for a pending action."""

    decision: Literal["approve", "reject"]
    reason: str

    @field_validator("reason")
    @classmethod
    def require_nonempty_reason(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("A decision reason is required.")
        return value.strip()


class ApprovalRequest(BaseModel):
    """Staff decision request for all actions in one pending interrupt."""

    thread_id: UUID4
    decisions: list[StaffDecision]


def _error_payload(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


def _thread_config(thread_id: str) -> dict[str, dict[str, str]]:
    return {"configurable": {"thread_id": thread_id}}


def _run_agent_turn(
    agent: Any,
    graph_input: Any,
    config: dict[str, Any],
) -> list[dict[str, Any]]:
    pending_actions: list[dict[str, Any]] = []
    for chunk in agent.stream(
        graph_input,
        config=config,
        stream_mode="updates",
        version="v2",
    ):
        if not isinstance(chunk, dict):
            continue
        updates = chunk.get("data")
        if not isinstance(updates, dict):
            continue
        interrupts = updates.get("__interrupt__")
        if not isinstance(interrupts, (list, tuple)):
            continue
        for interrupt in interrupts:
            value = getattr(interrupt, "value", None)
            if not isinstance(value, dict):
                raise RuntimeError("The agent returned an invalid approval request.")
            actions = value.get("action_requests", [])
            if not isinstance(actions, list):
                raise RuntimeError("The agent returned invalid approval actions.")
            for action in actions:
                if not isinstance(action, dict):
                    raise RuntimeError("The agent returned an invalid approval action.")
                pending_actions.append(action)
    return pending_actions


def _approval_details(action: dict[str, Any], store: Store) -> dict[str, Any]:
    tool_name = action.get("name")
    args = action.get("args")
    if tool_name != "issue_refund" or not isinstance(args, dict):
        raise RuntimeError("The agent returned an unsupported approval action.")

    order_id = str(args.get("order_id", ""))
    sku = str(args.get("sku", ""))
    reason = str(args.get("reason", ""))
    check = store.check_refund(order_id, sku, reason)
    return {
        "tool": tool_name,
        "order_id": mask_pii(order_id),
        "sku": mask_pii(sku),
        "reason": mask_pii(reason),
        "eligible": check["eligible"],
        "amount": check["amount"] if check["eligible"] else 0,
        "message": mask_pii(check["message"]),
    }


def _final_reply(agent: Any, config: dict[str, Any]) -> str:
    messages = agent.get_state(config).values.get("messages", [])
    latest_ai = next(
        (message for message in reversed(messages) if isinstance(message, AIMessage)),
        None,
    )
    if latest_ai is None:
        raise RuntimeError("The agent completed without a final assistant reply.")

    content = latest_ai.content
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    text_parts = [
        block["text"]
        for block in content
        if isinstance(block, dict)
        and block.get("type") == "text"
        and isinstance(block.get("text"), str)
    ]
    return "\n".join(text_parts)


def create_app(
    model: BaseChatModel | None = None,
    store: Store | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    log_path: str | Path = _DEFAULT_LOG_PATH,
    staff_token: str | None = None,
    allowed_origins: Sequence[str] | None = None,
) -> FastAPI:
    """Build an isolated API instance with injected test dependencies."""
    load_dotenv()
    resolved_staff_token = (
        staff_token
        if staff_token is not None
        else os.environ.get("STAFF_API_TOKEN", "")
    )
    if not resolved_staff_token.strip():
        raise RuntimeError(
            "STAFF_API_TOKEN is required to start the API service."
        )

    if allowed_origins is None:
        origins = [
            origin.strip()
            for origin in os.environ.get("FRONTEND_ORIGINS", "").split(",")
            if origin.strip()
        ]
    else:
        origins = [origin.strip() for origin in allowed_origins if origin.strip()]
    if "*" in origins:
        raise ValueError("FRONTEND_ORIGINS must not contain a wildcard.")

    active_model = get_model() if model is None else model
    active_store = Store() if store is None else store
    active_checkpointer = InMemorySaver() if checkpointer is None else checkpointer
    active_log_path = Path(log_path)
    agent = build_agent(
        active_model,
        active_store,
        checkpointer=active_checkpointer,
        log_path=active_log_path,
    )

    app = FastAPI(title="QuickBasket Support API")
    app.state.agent = agent
    app.state.store = active_store
    app.state.log_path = active_log_path
    app.state.pending_actions = {}
    app.state.thread_locks = {}
    thread_locks_guard = Lock()

    def lock_for_thread(thread_id: str) -> Any:
        with thread_locks_guard:
            return app.state.thread_locks.setdefault(thread_id, Lock())

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    bearer_scheme = HTTPBearer(auto_error=False)

    async def require_staff_auth(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    ) -> None:
        if (
            credentials is None
            or credentials.scheme.casefold() != "bearer"
            or not secrets.compare_digest(
                credentials.credentials.encode("utf-8"),
                resolved_staff_token.encode("utf-8"),
            )
        ):
            raise HTTPException(
                status_code=401,
                detail={
                    "code": "unauthorized",
                    "message": "Valid staff authorization is required.",
                },
                headers={"WWW-Authenticate": "Bearer"},
            )

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        request: Request,
        error: RequestValidationError,
    ) -> JSONResponse:
        del request, error
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                "invalid_request",
                "The request does not match the endpoint contract.",
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request,
        error: StarletteHTTPException,
    ) -> JSONResponse:
        del request
        detail = error.detail
        if isinstance(detail, dict):
            code = str(detail.get("code", "request_failed"))
            message = str(detail.get("message", "The request could not be completed."))
        else:
            code = "request_failed"
            message = str(detail)
        return JSONResponse(
            status_code=error.status_code,
            content=_error_payload(code, message),
            headers=error.headers,
        )

    @app.exception_handler(Exception)
    async def handle_internal_error(
        request: Request,
        error: Exception,
    ) -> JSONResponse:
        del request
        log_event(
            active_log_path,
            "error",
            level="ERROR",
            where="api",
            error=type(error).__name__,
        )
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                "internal_error",
                "The server could not complete the request.",
            ),
        )

    def handle_chat(request: ChatRequest, thread_id: str) -> dict[str, Any]:
        pending_by_thread: dict[str, list[dict[str, Any]]] = (
            app.state.pending_actions
        )
        if thread_id in pending_by_thread:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "approval_pending",
                    "message": "This conversation is waiting for staff review.",
                },
            )

        log_event(
            active_log_path,
            "message_in",
            thread_id=thread_id,
            text=request.message,
            chars=len(request.message),
        )
        config = _thread_config(thread_id)
        pending_actions = _run_agent_turn(
            agent,
            {"messages": [HumanMessage(content=request.message)]},
            config,
        )
        if pending_actions:
            pending_by_thread[thread_id] = pending_actions
            return {
                "thread_id": thread_id,
                "reply": None,
                "pending_approvals": [
                    _approval_details(action, active_store)
                    for action in pending_actions
                ],
            }

        reply = _final_reply(agent, config)
        log_event(
            active_log_path,
            "message_out",
            thread_id=thread_id,
            text=reply,
        )
        return {
            "thread_id": thread_id,
            "reply": reply,
            "pending_approvals": [],
        }

    @app.post("/chat")
    def chat(request: ChatRequest) -> dict[str, Any]:
        thread_id = str(request.thread_id)
        with lock_for_thread(thread_id):
            return handle_chat(request, thread_id)

    def handle_approval(
        request: ApprovalRequest,
        thread_id: str,
    ) -> dict[str, Any]:
        pending_by_thread: dict[str, list[dict[str, Any]]] = (
            app.state.pending_actions
        )
        pending_actions = pending_by_thread.get(thread_id)
        if pending_actions is None:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "approval_not_pending",
                    "message": "This conversation has no pending staff approval.",
                },
            )
        if len(request.decisions) != len(pending_actions):
            raise HTTPException(
                status_code=422,
                detail={
                    "code": "invalid_decision_count",
                    "message": "Provide one decision for each pending action.",
                },
            )

        resume_decisions: list[dict[str, str]] = []
        for action, decision in zip(pending_actions, request.decisions):
            tool_name = str(action.get("name", "unknown"))
            log_event(
                active_log_path,
                "approval",
                thread_id=thread_id,
                tool=tool_name,
                decision=decision.decision,
                reason=decision.reason,
            )
            if decision.decision == "approve":
                resume_decisions.append({"type": "approve"})
            else:
                resume_decisions.append(
                    {"type": "reject", "message": decision.reason}
                )

        config = _thread_config(thread_id)
        next_pending_actions = _run_agent_turn(
            agent,
            Command(resume={"decisions": resume_decisions}),
            config,
        )
        if next_pending_actions:
            pending_by_thread[thread_id] = next_pending_actions
            return {
                "thread_id": thread_id,
                "reply": None,
                "pending_approvals": [
                    _approval_details(action, active_store)
                    for action in next_pending_actions
                ],
            }

        pending_by_thread.pop(thread_id, None)
        reply = _final_reply(agent, config)
        log_event(
            active_log_path,
            "message_out",
            thread_id=thread_id,
            text=reply,
        )
        return {
            "thread_id": thread_id,
            "reply": reply,
            "pending_approvals": [],
        }

    @app.post("/approve")
    def approve(
        request: ApprovalRequest,
        _: None = Depends(require_staff_auth),
    ) -> dict[str, Any]:
        thread_id = str(request.thread_id)
        with lock_for_thread(thread_id):
            return handle_approval(request, thread_id)

    @app.get("/tickets", dependencies=[Depends(require_staff_auth)])
    def list_tickets() -> list[dict[str, Any]]:
        return [
            {**ticket, "summary": mask_pii(ticket["summary"])}
            for ticket in active_store.list_tickets()
        ]

    @app.get("/refunds", dependencies=[Depends(require_staff_auth)])
    def list_refunds() -> list[dict[str, Any]]:
        return [
            {**refund, "reason": mask_pii(refund["reason"])}
            for refund in active_store.list_refunds()
        ]

    @app.get("/logs/summary", dependencies=[Depends(require_staff_auth)])
    def logs_summary() -> dict[str, int]:
        return summarize_logs(active_log_path)

    return app
