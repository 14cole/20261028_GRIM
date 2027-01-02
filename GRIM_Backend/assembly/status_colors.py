"""Colors of texts and marks in the Assembly, PO Solver and Full Wave tabs that can be read on the theme in use."""
from __future__ import annotations

# On a light theme, on a dark one.
_TODO, _DONE, _ERROR = ("#92400e", "#d97706"), ("#166534", "#22a45a"), ("#991b1b", "#e27163")
_dark = True
# For a list whose rows have two colors: Windows 11 would fill the cell at the mouse like a selected one.
PLAIN_AT_MOUSE = "QTableView::item:hover:!selected { background: transparent; }"


def follow(palette) -> None:
    """Take the shades that can be read on this application palette."""

    global _dark
    _dark = bool(palette.get("is_dark", True))


def shade(pair) -> str:
    """The one of (on a light theme, on a dark one) that is in use."""

    return pair[_dark]


def todo() -> str:
    return shade(_TODO)


def done() -> str:
    return shade(_DONE)


def error() -> str:
    return shade(_ERROR)
