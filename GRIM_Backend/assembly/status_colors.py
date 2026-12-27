"""The colors of "to do" and "done" texts in the Assembly tab, readable on the theme in use."""
from __future__ import annotations

_TODO, _DONE = ("#92400e", "#d97706"), ("#166534", "#22a45a")      # on a light theme, on a dark one
_dark = True


def follow(palette) -> None:
    """Take the shades that can be read on this application palette."""

    global _dark
    _dark = bool(palette.get("is_dark", True))


def todo() -> str:
    return _TODO[_dark]


def done() -> str:
    return _DONE[_dark]
