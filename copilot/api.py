"""HTTP API for guarded QuickBasket chat and authenticated staff operations."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
import os
import secrets
from pathlib import Path
from typing import Any, Literal, Sequence
from urllib.parse import urlsplit

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command
from psycopg import Error as PsycopgError
from psycopg_pool import PoolTimeout
from pydantic import BaseModel, UUID4, field_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

from copilot.agent import build_agent, thread_config
from copilot.config import get_model
from copilot.logs import EventSink, LocalEventSink, log_event, redact_text
from copilot.persistence import (
    InMemoryRuntimeState,
    PostgresEventSink,
    PostgresRuntimeState,
    PostgresStore,
    RuntimeState,
    ThreadBusyError,
    create_runtime_pool,
)
from copilot.safety import check_input, mask_pii
from copilot.store import Store

_DEFAULT_LOG_PATH = Path("logs/copilot.jsonl")
_FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
_STAFF_SESSION_COOKIE = "qb_staff_session"
_STAFF_SESSION_TTL_SECONDS = 30 * 60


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


class StaffLoginRequest(BaseModel):
    """Browser staff sign-in request."""

    password: str


def _error_payload(code: str, message: str) -> dict[str, dict[str, str]]:
    return {"error": {"code": code, "message": message}}


def _actions_from_interrupts(interrupts: Sequence[Any]) -> list[dict[str, Any]]:
    pending_actions: list[dict[str, Any]] = []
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


def _actions_from_checkpoint(snapshot: Any) -> list[dict[str, Any]]:
    tasks = getattr(snapshot, "tasks", ())
    if not isinstance(tasks, (list, tuple)):
        return []

    pending_actions: list[dict[str, Any]] = []
    for task in tasks:
        interrupts = getattr(task, "interrupts", ())
        if isinstance(interrupts, (list, tuple)):
            pending_actions.extend(_actions_from_interrupts(interrupts))
    return pending_actions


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
        pending_actions.extend(_actions_from_interrupts(interrupts))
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


def _chat_input_message(message: str, durable: bool) -> HumanMessage:
    if not durable:
        return HumanMessage(content=message)
    reason = check_input(message)
    return HumanMessage(
        content=redact_text(message),
        additional_kwargs={
            "quickbasket_input_checked": True,
            "quickbasket_guardrail_reason": reason,
        },
    )


def create_staff_app(
    model: BaseChatModel | None = None,
    store: Store | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
    log_path: str | Path = _DEFAULT_LOG_PATH,
    staff_token: str | None = None,
    allowed_origins: Sequence[str] | None = None,
    staff_login_password: str | None = None,
    session_cookie_secure: bool | None = None,
    runtime_state: RuntimeState | None = None,
    event_sink: EventSink | None = None,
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
    resolved_staff_login_password = (
        staff_login_password
        if staff_login_password is not None
        else os.environ.get("STAFF_LOGIN_PASSWORD", "")
    )
    if session_cookie_secure is None:
        secure_setting = os.environ.get(
            "STAFF_SESSION_COOKIE_SECURE", "true"
        ).strip().casefold()
        if secure_setting not in {"true", "false"}:
            raise ValueError(
                "STAFF_SESSION_COOKIE_SECURE must be true or false."
            )
        resolved_session_cookie_secure = secure_setting == "true"
    else:
        resolved_session_cookie_secure = session_cookie_secure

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

    active_log_path = Path(log_path)
    database_url = os.environ.get("DATABASE_URL", "").strip()
    running_on_vercel = bool(
        os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV")
    )
    if running_on_vercel and not database_url:
        raise RuntimeError(
            "DATABASE_URL is required for the Vercel database-backed API."
        )

    pool = create_runtime_pool(database_url) if database_url else None
    if pool is not None and running_on_vercel and log_path == _DEFAULT_LOG_PATH:
        active_log_path = Path("/tmp/quickbasket/copilot.jsonl")
    active_event_sink = (
        event_sink
        if event_sink is not None
        else PostgresEventSink(pool, active_log_path)
        if pool is not None
        else LocalEventSink(active_log_path)
    )
    active_store = (
        store
        if store is not None
        else PostgresStore(pool, event_sink=active_event_sink)
        if pool is not None
        else Store()
    )
    if isinstance(active_store, PostgresStore):
        active_store.event_sink = active_event_sink
    elif event_sink is not None:
        setattr(active_store, "event_sink", active_event_sink)
    active_checkpointer = (
        checkpointer
        if checkpointer is not None
        else PostgresSaver(pool)
        if pool is not None
        else InMemorySaver()
    )
    active_runtime_state = (
        runtime_state
        if runtime_state is not None
        else PostgresRuntimeState(pool)
        if pool is not None
        else InMemoryRuntimeState()
    )
    active_model = get_model() if model is None else model
    agent = build_agent(
        active_model,
        active_store,
        checkpointer=active_checkpointer,
        log_path=active_log_path,
    )

    if pool is None:
        app = FastAPI(title="QuickBasket Support API")
    else:
        @asynccontextmanager
        async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
            try:
                yield
            finally:
                pool.close()

        app = FastAPI(
            title="QuickBasket Support API",
            lifespan=lifespan,
        )
    app.state.agent = agent
    app.state.store = active_store
    app.state.log_path = active_log_path
    app.state.runtime_state = active_runtime_state
    app.state.event_sink = active_event_sink
    app.state.pending_actions = getattr(
        active_runtime_state,
        "pending_actions",
        {},
    )
    app.state.pending_actions_lock = getattr(
        active_runtime_state,
        "pending_actions_lock",
        None,
    )
    app.state.staff_sessions = getattr(
        active_runtime_state,
        "staff_sessions",
        {},
    )
    app.state.staff_sessions_lock = getattr(
        active_runtime_state,
        "staff_sessions_lock",
        None,
    )
    app.state.thread_locks = getattr(active_runtime_state, "_thread_locks", {})
    if pool is not None:
        app.state.database_pool = pool

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

    bearer_scheme = HTTPBearer(auto_error=False)

    def unauthorized() -> HTTPException:
        return HTTPException(
            status_code=401,
            detail={
                "code": "unauthorized",
                "message": "Valid staff authorization is required.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )

    def require_same_origin(request: Request) -> None:
        origin = request.headers.get("origin")
        host = request.headers.get("host")
        if origin is None or host is None:
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "cross_origin_request",
                    "message": "This staff request must come from the same origin.",
                },
            )

        parsed_origin = urlsplit(origin)
        expected_origin = urlsplit(f"{request.url.scheme}://{host}")
        if (
            parsed_origin.scheme.casefold() != expected_origin.scheme.casefold()
            or parsed_origin.netloc.casefold() != expected_origin.netloc.casefold()
            or parsed_origin.path not in {"", "/"}
            or parsed_origin.query
            or parsed_origin.fragment
        ):
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "cross_origin_request",
                    "message": "This staff request must come from the same origin.",
                },
            )

    def valid_session(request: Request) -> bool:
        session_id = request.cookies.get(_STAFF_SESSION_COOKIE)
        if not session_id:
            return False
        return active_runtime_state.valid_staff_session(session_id)

    async def require_staff_auth(
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    ) -> None:
        if credentials is not None:
            if (
                credentials.scheme.casefold() == "bearer"
                and secrets.compare_digest(
                    credentials.credentials.encode("utf-8"),
                    resolved_staff_token.encode("utf-8"),
                )
            ):
                return
            raise unauthorized()

        if not valid_session(request):
            raise unauthorized()
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            require_same_origin(request)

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

    async def handle_storage_error(
        request: Request,
        error: PsycopgError | PoolTimeout,
    ) -> JSONResponse:
        del request
        if pool is None:
            active_event_sink.write(
                "error",
                level="ERROR",
                where="storage",
                error=type(error).__name__,
            )
        else:
            log_event(
                active_log_path,
                "error",
                level="ERROR",
                where="storage",
                error=type(error).__name__,
            )
        return JSONResponse(
            status_code=503,
            content=_error_payload(
                "storage_unavailable",
                "Durable storage is temporarily unavailable. Please retry.",
            ),
        )

    app.add_exception_handler(PsycopgError, handle_storage_error)
    app.add_exception_handler(PoolTimeout, handle_storage_error)

    @app.exception_handler(Exception)
    async def handle_internal_error(
        request: Request,
        error: Exception,
    ) -> JSONResponse:
        del request
        try:
            active_event_sink.write(
                "error",
                level="ERROR",
                where="api",
                error=type(error).__name__,
            )
        except (PsycopgError, PoolTimeout):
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

    def recover_pending_actions(
        thread_id: str,
    ) -> list[dict[str, Any]] | None:
        pending_actions = active_runtime_state.get_pending_actions(thread_id)
        if pending_actions is None:
            return None
        if pending_actions:
            return pending_actions

        snapshot = agent.get_state(thread_config(thread_id))
        recovered_actions = _actions_from_checkpoint(snapshot)
        if recovered_actions:
            active_runtime_state.set_pending_actions(
                thread_id,
                recovered_actions,
            )
            return recovered_actions

        if active_runtime_state.thread_is_active(thread_id):
            return None

        active_runtime_state.clear_pending_actions(thread_id)
        return None

    @app.post("/staff/login")
    def staff_login(
        login: StaffLoginRequest,
        request: Request,
    ) -> JSONResponse:
        require_same_origin(request)
        if not resolved_staff_login_password.strip():
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "staff_login_unavailable",
                    "message": "Staff sign-in is not configured.",
                },
            )
        if not secrets.compare_digest(
            login.password.encode("utf-8"),
            resolved_staff_login_password.encode("utf-8"),
        ):
            raise unauthorized()

        session_id = secrets.token_urlsafe(32)
        active_runtime_state.create_staff_session(
            session_id,
            _STAFF_SESSION_TTL_SECONDS,
        )

        response = JSONResponse({"ok": True})
        response.set_cookie(
            key=_STAFF_SESSION_COOKIE,
            value=session_id,
            max_age=_STAFF_SESSION_TTL_SECONDS,
            httponly=True,
            secure=resolved_session_cookie_secure,
            samesite="strict",
            path="/",
        )
        return response

    @app.post("/staff/logout")
    def staff_logout(request: Request) -> JSONResponse:
        require_same_origin(request)
        session_id = request.cookies.get(_STAFF_SESSION_COOKIE)
        if session_id:
            active_runtime_state.revoke_staff_session(session_id)

        response = JSONResponse({"ok": True})
        response.delete_cookie(
            key=_STAFF_SESSION_COOKIE,
            httponly=True,
            secure=resolved_session_cookie_secure,
            samesite="strict",
            path="/",
        )
        return response

    def handle_chat(request: ChatRequest, thread_id: str) -> dict[str, Any]:
        if recover_pending_actions(thread_id) is not None:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "approval_pending",
                    "message": "This conversation is waiting for staff review.",
                },
            )

        active_event_sink.write(
            "message_in",
            thread_id=thread_id,
            text=request.message,
            chars=len(request.message),
        )
        active_runtime_state.mark_thread_active(thread_id)
        config = thread_config(thread_id)
        pending_actions = _run_agent_turn(
            agent,
            {"messages": [_chat_input_message(request.message, pool is not None)]},
            config,
        )
        if pending_actions:
            active_runtime_state.set_pending_actions(thread_id, pending_actions)
            return {
                "thread_id": thread_id,
                "reply": None,
                "pending_approvals": [
                    _approval_details(action, active_store)
                    for action in pending_actions
                ],
            }

        active_runtime_state.clear_pending_actions(thread_id)
        reply = _final_reply(agent, config)
        active_event_sink.write(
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
        try:
            with active_runtime_state.lock_thread(thread_id):
                return handle_chat(request, thread_id)
        except ThreadBusyError as error:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "thread_busy",
                    "message": "This conversation is busy with another request.",
                },
            ) from error

    def handle_approval(
        request: ApprovalRequest,
        thread_id: str,
    ) -> dict[str, Any]:
        pending_actions = recover_pending_actions(thread_id)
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
            active_event_sink.write(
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
                    {
                        "type": "reject",
                        "message": (
                            redact_text(decision.reason)
                            if pool is not None
                            else decision.reason
                        ),
                    }
                )

        config = thread_config(thread_id)
        next_pending_actions = _run_agent_turn(
            agent,
            Command(resume={"decisions": resume_decisions}),
            config,
        )
        if next_pending_actions:
            active_runtime_state.set_pending_actions(
                thread_id,
                next_pending_actions,
            )
            return {
                "thread_id": thread_id,
                "reply": None,
                "pending_approvals": [
                    _approval_details(action, active_store)
                    for action in next_pending_actions
                ],
            }

        active_runtime_state.clear_pending_actions(thread_id)
        reply = _final_reply(agent, config)
        active_event_sink.write(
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
        try:
            with active_runtime_state.lock_thread(thread_id):
                return handle_approval(request, thread_id)
        except ThreadBusyError as error:
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "thread_busy",
                    "message": "This conversation is busy with another request.",
                },
            ) from error

    @app.get("/tickets", dependencies=[Depends(require_staff_auth)])
    def list_tickets() -> list[dict[str, Any]]:
        return [
            {**ticket, "summary": mask_pii(ticket["summary"])}
            for ticket in active_store.list_tickets()
        ]

    @app.get("/approvals", dependencies=[Depends(require_staff_auth)])
    def list_approvals() -> list[dict[str, Any]]:
        pending_snapshot = active_runtime_state.list_pending_actions()
        recovered_snapshot: list[tuple[str, list[dict[str, Any]]]] = []
        for thread_id, _ in pending_snapshot:
            actions = recover_pending_actions(thread_id)
            if actions is not None:
                recovered_snapshot.append((thread_id, actions))
        return [
            {
                "thread_id": thread_id,
                "pending_approvals": [
                    _approval_details(action, active_store)
                    for action in actions
                ],
            }
            for thread_id, actions in recovered_snapshot
        ]

    @app.get("/refunds", dependencies=[Depends(require_staff_auth)])
    def list_refunds() -> list[dict[str, Any]]:
        return [
            {**refund, "reason": mask_pii(refund["reason"])}
            for refund in active_store.list_refunds()
        ]

    @app.get("/logs/summary", dependencies=[Depends(require_staff_auth)])
    def logs_summary() -> dict[str, int]:
        return active_event_sink.summarize()

    @app.get("/", include_in_schema=False)
    def frontend_index() -> FileResponse:
        return FileResponse(_FRONTEND_DIR / "index.html")

    app.mount(
        "/assets",
        StaticFiles(directory=_FRONTEND_DIR),
        name="frontend-assets",
    )

    return app


class LoginBody(BaseModel):
    customer_id: str
    last4: str


class CustomerMessage(BaseModel):
    chat_id: str
    message: str


def create_app(
    model: Any = None,
    store: Store | None = None,
    desk: Any = None,
    search: Any = None,
    customers: dict | None = None,
    log_path: str | Path = _DEFAULT_LOG_PATH,
    frontend_origin: str | None = None,
    max_messages: int | None = None,
    **staff: Any,
) -> FastAPI:
    if staff:
        return create_staff_app(model=model, store=store, log_path=log_path, **staff)
    from copilot.customer_agent import (
        build_customer_agent,
        chat_once,
        check_login,
        load_customers,
    )
    from copilot.knowledge import configured_search
    from threading import RLock

    load_dotenv()
    customers = load_customers() if customers is None else customers
    model = model if model is not None else get_model()
    from copilot.tickets import TicketDesk, detect_handover
    from copilot.triage import _message_order_id

    db = os.getenv("DB_PATH", "db/quickbasket.db")
    store = store if store is not None else Store(db_path=db)
    desk = desk if desk is not None else TicketDesk(db)
    if isinstance(desk, TicketDesk):
        desk.model = model
        desk.log_path = log_path
    search = search if search is not None else configured_search()
    agent = build_customer_agent(
        model, store, desk, search, customers, log_path=log_path
    )
    app = FastAPI(title="QuickBasket Customer Assistant")
    origin = frontend_origin or os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )
    from time import monotonic
    from collections import defaultdict, deque

    sessions: dict[str, str] = {}
    failures = defaultdict(deque)
    blocked_until = {}
    messages = defaultdict(deque)
    limit = (
        max_messages
        if max_messages is not None
        else int(os.getenv("MAX_MESSAGES_PER_10_MIN", "20"))
    )
    counters = RLock()

    def recent(queue: deque, now: float) -> deque:
        while queue and queue[0] <= now - 600:
            queue.popleft()
        return queue

    def limited(cid: str) -> None:
        log_event(log_path, "rate_limited", "WARNING", customer_id=cid)
        raise HTTPException(429, "Please wait a few minutes before trying again.")

    customer_locks = {cid: RLock() for cid in customers}
    bearer = HTTPBearer(auto_error=False)

    def sanitize(text: str) -> str:
        for token in tuple(sessions):
            text = text.replace(token, "[REDACTED]")
        return redact_text(text)

    def identity(auth: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
        cid = sessions.get(auth.credentials) if auth else None
        if not cid:
            raise HTTPException(401, "Please log in.")
        return cid

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/api/login")
    def login(body: LoginBody) -> dict:
        cid = sanitize(body.customer_id)
        with counters:
            now = monotonic()
            if blocked_until.get(cid, 0) > now:
                limited(cid)
            ok = check_login(customers, cid, body.last4)
            if ok:
                failures.pop(cid, None)
            else:
                attempts = recent(failures[cid], now)
                attempts.append(now)
                if len(attempts) >= 5:
                    blocked_until[cid] = now + 600
                    attempts.clear()
        log_event(
            log_path, "login", "INFO" if ok else "WARNING", customer_id=cid, ok=ok
        )
        if not ok:
            raise HTTPException(401, "Wrong customer ID or digits.")
        token = secrets.token_urlsafe(32)
        sessions[token] = cid
        return dict(token=token, customer_id=cid, name=customers[cid]["name"])

    @app.post("/api/logout")
    def logout(
        cid: str = Depends(identity),
        auth: HTTPAuthorizationCredentials = Depends(bearer),
    ) -> dict:
        sessions.pop(auth.credentials, None)
        return {"ok": True}

    @app.get("/api/tickets")
    def tickets(cid: str = Depends(identity)) -> dict:
        return {"tickets": desk.for_customer(cid)}

    @app.post("/api/chat")
    def customer_chat(body: CustomerMessage, cid: str = Depends(identity)) -> dict:
        with counters:
            now = monotonic()
            queue = recent(messages[cid], now)
            if len(queue) >= limit:
                limited(cid)
            queue.append(now)
        with customer_locks[cid]:
            body.message = sanitize(body.message)
            body.chat_id = sanitize(body.chat_id)
            reason = detect_handover(body.message)
            oid = _message_order_id(body.message)
            if oid not in customers[cid]["order_ids"]:
                oid = None
            ticket = None
            if reason:
                ticket = desk.create(
                    cid,
                    reason,
                    body.message[:200],
                    order_id=oid,
                    chat_summary=body.message,
                )
            result = chat_once(agent, cid, body.chat_id, body.message, handover=ticket)
        return dict(chat_id=body.chat_id, **result)

    web = Path(__file__).resolve().parent.parent / "web"
    if not web.is_dir():
        web = _FRONTEND_DIR / "web"
    app.mount("/web", StaticFiles(directory=web), name="web")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(web / "index.html")

    return app
