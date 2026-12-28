"""Terminal chat and JSONL log commands for QuickBasket support."""

from __future__ import annotations

import argparse
import os
import json
import sys
from collections import deque
from pathlib import Path
from typing import Any
from uuid import uuid4

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

from copilot.agent import build_agent, thread_config
from copilot.config import get_model
from copilot.logs import log_event, summarize_logs
from copilot.safety import mask_pii
from copilot.store import Store
from copilot.triage import triage_message

LOG_PATH = Path("logs/copilot.jsonl")


def _positive_int(value: str) -> int:
    try:
        count = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError("must be a positive integer") from error
    if count < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return count


def _print_progress(chunk: object) -> list[Any]:
    if not isinstance(chunk, dict) or chunk.get("type") != "updates":
        return []
    updates = chunk.get("data")
    if not isinstance(updates, dict):
        return []

    if "__interrupt__" in updates:
        interrupts = updates["__interrupt__"]
        return list(interrupts) if isinstance(interrupts, (list, tuple)) else []

    for step, update in updates.items():
        if step != "model" or not isinstance(update, dict):
            continue
        messages = update.get("messages")
        if not isinstance(messages, list) or not messages:
            continue
        message = messages[-1]
        if not isinstance(message, AIMessage):
            continue
        for tool_call in message.tool_calls:
            print(f"Using tool: {tool_call['name']}")
    return []


def _stream_agent(agent: Any, graph_input: Any, config: dict[str, Any]) -> list[Any]:
    pending_interrupts: list[Any] = []
    for chunk in agent.stream(
        graph_input,
        config=config,
        stream_mode="updates",
        version="v2",
    ):
        pending_interrupts = _print_progress(chunk) or pending_interrupts
    return pending_interrupts


def _refund_details(
    store: Store,
    order_id: str,
    sku: str,
    reason: str,
) -> tuple[str, bool, int, str]:
    order = store.get_order(order_id)
    item_name = sku
    if order is not None:
        item = next(
            (
                order_item
                for order_item in order["items"]
                if order_item["sku"].casefold() == sku.casefold()
            ),
            None,
        )
        if item is not None:
            item_name = f"{item['name']} ({sku})"
    check = store.check_refund(order_id, sku, reason)
    amount = check["amount"] if check["eligible"] else 0
    return item_name, check["eligible"], amount, check["message"]


def _staff_decisions(
    interrupts: list[Any],
    store: Store,
    thread_id: str,
) -> list[dict[str, str]]:
    decisions: list[dict[str, str]] = []
    for interrupt in interrupts:
        action_requests = interrupt.value.get("action_requests", [])
        for action in action_requests:
            tool_name = str(action.get("name", "unknown"))
            args = action.get("args", {})
            if not isinstance(args, dict):
                args = {}
            order_id = str(args.get("order_id", ""))
            sku = str(args.get("sku", ""))
            reason = str(args.get("reason", ""))

            if tool_name == "issue_refund":
                item_name, eligible, amount, check_message = _refund_details(
                    store, order_id, sku, reason
                )
                print(
                    "Refund approval required: "
                    f"order {order_id}; item {item_name}; "
                    f"reason {mask_pii(reason)}; "
                    f"eligible {eligible}; checked amount Rs {amount}; "
                    f"{check_message}"
                )
            else:
                print(f"Approval required for tool: {tool_name}")

            while True:
                decision = input("Decision (approve/reject): ").strip().casefold()
                if decision not in {"approve", "reject"}:
                    print("Enter approve or reject.")
                    continue
                staff_reason = input("Reason for this decision: ").strip()
                if not staff_reason:
                    print("A reason is required.")
                    continue
                break

            log_event(
                LOG_PATH,
                "approval",
                thread_id=thread_id,
                tool=tool_name,
                decision=decision,
                reason=staff_reason,
            )
            decision_entry = {"type": decision}
            if decision == "reject":
                decision_entry["message"] = staff_reason
            decisions.append(decision_entry)
    return decisions


def _final_response(agent: Any, config: dict[str, Any]) -> str:
    messages = agent.get_state(config).values.get("messages", [])
    if not messages or not isinstance(messages[-1], AIMessage):
        raise RuntimeError("The agent completed without a final assistant reply.")

    content = messages[-1].content
    if isinstance(content, str):
        return content
    text_parts = [
        str(block["text"])
        for block in content
        if isinstance(block, dict)
        and block.get("type") == "text"
        and isinstance(block.get("text"), str)
    ]
    return "\n".join(text_parts)


def chat(db_path: str | None = None) -> int:
    """Run the staff chat until `exit`, isolating conversations by thread ID."""
    try:
        model = get_model()
    except (RuntimeError, ValueError) as error:
        log_event(
            LOG_PATH,
            "error",
            level="ERROR",
            where="config",
            error=type(error).__name__,
        )
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1

    store = Store(db_path=db_path) if db_path else Store()
    agent = build_agent(model, store, log_path=LOG_PATH)
    thread_id = str(uuid4())
    print("QuickBasket support chat. Type 'new' for a fresh chat or 'exit' to stop.")

    while True:
        try:
            text = input("> ")
        except EOFError:
            break
        command = text.strip().casefold()
        if command == "exit":
            break
        if command == "new":
            thread_id = str(uuid4())
            print("Started a new chat.")
            continue

        log_event(
            LOG_PATH,
            "message_in",
            thread_id=thread_id,
            text=text,
            chars=len(text),
        )
        config = thread_config(thread_id)
        interrupts = _stream_agent(
            agent,
            {"messages": [HumanMessage(content=text)]},
            config,
        )
        while interrupts:
            decisions = _staff_decisions(interrupts, store, thread_id)
            interrupts = _stream_agent(
                agent,
                Command(resume={"decisions": decisions}),
                config,
            )

        response = _final_response(agent, config)
        log_event(
            LOG_PATH,
            "message_out",
            thread_id=thread_id,
            text=response,
        )
        print(response)
    return 0


def triage(text: str) -> int:
    """Classify one customer message and print its structured result."""
    try:
        model = get_model()
    except (RuntimeError, ValueError) as error:
        log_event(
            LOG_PATH,
            "error",
            level="ERROR",
            where="config",
            error=type(error).__name__,
        )
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1

    result = triage_message(text, model)
    print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
    return 0


def show_logs(last: int | None = None) -> int:
    """Print the exact summary or the requested number of recent log events."""
    if last is None:
        print(json.dumps(summarize_logs(LOG_PATH), indent=2))
        return 0
    if last < 1:
        raise ValueError("last must be a positive integer.")
    try:
        log_file = LOG_PATH.open("r", encoding="utf-8")
    except FileNotFoundError:
        print("No log file yet.")
        return 0

    with log_file:
        recent_lines = deque(log_file, maxlen=last)
    for line in recent_lines:
        print(json.dumps(json.loads(line), ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse the documented triage, chat, and log commands."""
    parser = argparse.ArgumentParser(prog="copilot")
    commands = parser.add_subparsers(dest="command", required=True)
    triage_parser = commands.add_parser(
        "triage",
        help="classify one customer support message",
    )
    triage_parser.add_argument("message")
    commands.add_parser("chat", help="start the QuickBasket support chat")
    logs_parser = commands.add_parser("logs", help="show support chat logs")
    logs_parser.add_argument(
        "--last",
        type=_positive_int,
        metavar="N",
        help="display the most recent N events instead of the summary",
    )
    commands.add_parser("rebuild-index")
    staff = commands.add_parser("staff").add_subparsers(dest="action", required=True)
    for action in ("tickets", "ticket", "reply", "status", "approve", "reject"):
        sub = staff.add_parser(action)
        if action != "tickets":
            sub.add_argument("ticket_id")
        if action in ("reply", "status", "reject"):
            sub.add_argument("value")
    arguments = parser.parse_args(argv)
    if arguments.command == "staff":
        from dotenv import load_dotenv
        from copilot.tickets import (
            TicketDesk,
            approve_refund_ticket,
            reject_refund_ticket,
        )

        load_dotenv()
        db = os.getenv("DB_PATH", "db/quickbasket.db")
        desk = TicketDesk(db, log_path=LOG_PATH)
        tid = getattr(arguments, "ticket_id", None)
        result = {
            "tickets": desk.open_tickets,
            "ticket": lambda: desk.get(tid),
            "reply": lambda: desk.reply(tid, arguments.value),
            "status": lambda: desk.set_status(tid, arguments.value),
            "approve": lambda: approve_refund_ticket(desk, Store(db_path=db), tid),
            "reject": lambda: reject_refund_ticket(desk, tid, arguments.value),
        }[arguments.action]()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(
            result is None or isinstance(result, dict) and not result.get("ok", True)
        )
    if arguments.command == "rebuild-index":
        from copilot.knowledge import configured_search, build_index

        search = configured_search()
        try:
            print(build_index(search.client, search.embeddings, search.collection))
        finally:
            search.client.close()
        return 0

    if arguments.command == "triage":
        return triage(arguments.message)
    if arguments.command == "chat":
        from dotenv import load_dotenv

        load_dotenv()
        return chat(os.getenv("DB_PATH"))
    return show_logs(arguments.last)


if __name__ == "__main__":
    raise SystemExit(main())
