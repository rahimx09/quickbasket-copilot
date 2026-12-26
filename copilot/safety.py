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


def mask_pii(text: str) -> str:
    """Replace supported phone, CNIC, email, and card values with labels."""
    masked = _EMAIL_PATTERN.sub("[EMAIL]", text)
    masked = _CNIC_PATTERN.sub("[CNIC]", masked)
    masked = _CARD_PATTERN.sub("[CARD]", masked)
    return _PHONE_PATTERN.sub("[PHONE]", masked)
