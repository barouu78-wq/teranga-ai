"""Input normalization helpers shared by Teranga AI routes."""
from __future__ import annotations

import re
import unicodedata


CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
ZERO_WIDTH_CHARS = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")


def normalize(value: object) -> str:
    """Return a lowercase, accent-insensitive representation."""
    value = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(ch for ch in value if not unicodedata.combining(ch)).lower().strip()


def _without_controls(text: object) -> str:
    value = ZERO_WIDTH_CHARS.sub("", CONTROL_CHARS.sub("", str(text or "")))
    return value.replace("\r\n", "\n").replace("\r", "\n")


def sanitize_text(text: object, max_len: int) -> str:
    """Remove control characters and normalize whitespace safely."""
    value = re.sub(r"[ \t]{2,}", " ", _without_controls(text))
    return value.strip()[:max_len]


def sanitize_chat_text(text: object, max_len: int) -> str:
    """Conserver les retraits du code sans relâcher les limites du chat."""
    value = _without_controls(text)
    if "\n" not in value and "`" not in value:
        value = re.sub(r"[ \t]{2,}", " ", value)
    return value.strip()[:max_len]
