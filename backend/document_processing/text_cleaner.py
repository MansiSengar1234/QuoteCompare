"""Conservative text cleanup for extracted document content."""

import re


_CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_HORIZONTAL_WHITESPACE = re.compile(r"[^\S\n]+")
_EXCESSIVE_BLANK_LINES = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """Normalize whitespace and remove unwanted control characters.

    Line breaks are retained to preserve the source text's structure.
    Numbers, punctuation, and other meaningful text are left unchanged.
    """

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\t", " ")
    normalized = _CONTROL_CHARACTERS.sub("", normalized)
    normalized = _HORIZONTAL_WHITESPACE.sub(" ", normalized)

    lines = [line.strip() for line in normalized.split("\n")]
    normalized = "\n".join(lines)
    normalized = _EXCESSIVE_BLANK_LINES.sub("\n\n", normalized)

    return normalized.strip()