"""Tests for conservative text cleanup."""

from backend.document_processing.text_cleaner import clean_text


def test_clean_text_normalizes_whitespace_and_line_endings() -> None:
    text = "  Quote\tQ-100  \r\n\r\n\r\nItem   A:  2,500.00 \r\n"

    result = clean_text(text)

    assert result == "Quote Q-100\n\nItem A: 2,500.00"


def test_clean_text_removes_control_characters_and_keeps_values() -> None:
    text = "Subtotal: \x00100.00\x07\r\nTax: 18%"

    result = clean_text(text)

    assert result == "Subtotal: 100.00\nTax: 18%"


def test_clean_text_returns_empty_string_for_whitespace_only_input() -> None:
    assert clean_text(" \t\r\n ") == ""