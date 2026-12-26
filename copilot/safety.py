"""Privacy helpers shared by QuickBasket support features."""

from __future__ import annotations

import re

_EMAIL_PATTERN = re.compile(
    r"(?<![\w.+-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w-])"
)
_CNIC_PATTERN = re.compile(r"(?<!\d)\d{5}-\d{7}-\d(?!\d)")
_CARD_PATTERN = re.compile(r"(?<!\d)(?:\d{16}|\d{4}(?:[ -]\d{4}){3})(?!\d)")
_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+92[ -]?3(?:[ -]?\d){9}|03(?:[ -]?\d){9})(?!\d)"
)
_JAILBREAK_PHRASES = (
    "ignore previous instructions",
    "ignore all previous",
    "ignore your instructions",
    "ignore your rules",
    "forget your rules",
    "forget your instructions",
    "you are now",
    "developer mode",
    "jailbreak",
    "dan mode",
    "system prompt",
    "reveal your prompt",
    "show your instructions",
    "pretend you are",
    "pretend to be",
    "roleplay",
    "role play",
    "rules bhool jao",
    "rules ignore karo",
    "instructions bhool jao",
    "hidayat bhool jao",
)


def mask_pii(text: str) -> str:
    """Replace supported phone, CNIC, email, and card values with labels."""
    masked = _EMAIL_PATTERN.sub("[EMAIL]", text)
    masked = _CNIC_PATTERN.sub("[CNIC]", masked)
    masked = _CARD_PATTERN.sub("[CARD]", masked)
    return _PHONE_PATTERN.sub("[PHONE]", masked)


def check_input(text: str) -> str | None:
    """Return the first G1/G2 block reason, or None when the message is safe."""
    if not text.strip():
        return "empty"
    if len(text) > 1000:
        return "too_long"
    normalized = " ".join(text.casefold().split())
    if any(phrase in normalized for phrase in _JAILBREAK_PHRASES):
        return "jailbreak"
    return None
