"""Whether the fields that an operation combines were moved alike with Phase Center.

A field turned to another origin adds up with the others at the wrong phase.
That can also be what an engineer wants, to bring two files to one origin, so
the operation goes ahead and says which of its inputs were moved.
"""
from __future__ import annotations

import json
import os
import re
import sys
import warnings

import numpy as np

from GRIM_Backend.datasets.operations import operation_remark

_NOTE = re.compile(r"; moved by \([^()]*\) m in body axes$")
_SAME_ORIGIN_M = 1.0e-7
_HERE = os.path.dirname(os.path.abspath(__file__))


def phase_center_move(grid):
    """How far Phase Center moved the origin: x, y, z in m, or the note about it if that is not known.

    The offsets are in the axes that the file had then. They are taken out
    when the angles are changed later, and only the note is left.
    """
    try:
        record = json.loads(str(np.asarray(grid.extra["phase_center_translation_json"]).item()))
        return np.array(record["total_offset_m"], dtype=float).reshape(3)
    except (KeyError, TypeError, ValueError):
        reference = grid._declared_scalar_metadata("phase_reference")
        return reference if _NOTE.search(reference) else np.zeros(3)


def phase_center_words(move) -> str:
    """What was done to a file with this move; "" if it is where it was."""
    if isinstance(move, str):
        return "moved with Phase Center before its angles were changed"
    if not np.any(np.abs(move) > _SAME_ORIGIN_M):
        return ""
    offset = np.round(move, 9) + 0.0
    return f"moved by ({', '.join(f'{value:.6g}' for value in offset)}) m with Phase Center"


def _alike(first, second) -> bool:
    if isinstance(first, str) or isinstance(second, str):
        return isinstance(first, str) and isinstance(second, str) and first == second
    return bool(np.all(np.abs(first - second) <= _SAME_ORIGIN_M))


def phase_center_note(grids, names=None) -> str:
    """Which inputs Phase Center moved, if not all alike; "" if there is nothing to tell.

    An input without phase adds no field and doesn't count.
    """
    names = names or [f"input {index}" for index in range(1, len(grids) + 1)]
    groups = []
    for name, grid in zip(names, grids):
        move = phase_center_move(grid)
        for known, members in groups:
            if _alike(known, move):
                members.append((name, grid))
                break
        else:
            groups.append((move, [(name, grid)]))
    if len(groups) > 1:
        groups = [(move, [name for name, grid in members if grid.phase_coverage() != "none"])
                  for move, members in groups]
        groups = [(phase_center_words(move), members) for move, members in groups if members]
    if len(groups) < 2:
        return ""
    count = sum(len(members) for _words, members in groups)
    return "check the phase centers: " + "; ".join(
        (", ".join(members) if len(members) <= 3 else f"{len(members)} of {count} inputs")
        + (" was " if len(members) == 1 else " were ") + (words or "not moved")
        for words, members in sorted(groups, key=lambda group: not group[0]))


def record_phase_centers(grids, names=None) -> None:
    """Keep the note with the running operation, and tell the script that called it."""
    note = phase_center_note(grids, names)
    if not note or not operation_remark(phase_centers=note):
        return
    frame, level = sys._getframe(1), 2
    while frame is not None and os.path.dirname(os.path.abspath(frame.f_code.co_filename)) == _HERE:
        frame, level = frame.f_back, level + 1
    warnings.warn(f"{note[0].upper()}{note[1:]}.", UserWarning, stacklevel=level)
