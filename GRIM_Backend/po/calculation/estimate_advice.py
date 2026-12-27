"""How long the estimate of a body from its mesh takes, told before it starts."""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from ghost_backend.assembly.line_expansion import C0

_TRIED = (1, 17)    # numbers of frequencies that are timed


def in_words(seconds):
    """A rough time, such as ``4 minutes``."""
    if seconds < 15.0:
        return "a few seconds"
    if seconds < 90.0:
        return f"{10 * round(seconds / 10.0)} seconds"
    if seconds < 90.0 * 60.0:
        return f"{round(seconds / 60.0)} minutes"
    hours = seconds / 3600.0
    return f"{hours:.2g} hours" if hours < 9.95 else f"{round(hours):,} hours"


class Speed(NamedTuple):
    """Seconds that an estimate takes on this computer."""

    start: float
    frequency: float
    look: float
    look_and_frequency: float

    def seconds(self, looks, frequencies):
        return self.start + frequencies * self.frequency + looks * (
            self.look + frequencies * self.look_and_frequency)


def shape_of(mesh_cad, *, cancel_check=None):
    """The shape that an estimate makes of a mesh, in the units of the mesh."""
    from GRIM_Backend.geometry.frames import to_axis_frame
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape

    return MeshShape(to_axis_frame(np.array(mesh_cad, float)), cancel_check=cancel_check)


def measured_speed(shape, *, coated=False, bounces=None, cancel_check=None):
    """Try some looks around a shape, in bare metal or ``coated`` all over, with this many
    ``bounces`` (None: all). Neither its units nor the frequencies matter for this."""
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody
    from ghost_backend.execution.options import fresh_cpu_budget

    begun = time.perf_counter()
    body = MeshBody(shape, bounces=bounces, cancel_check=cancel_check)
    start = time.perf_counter() - begun
    workers = max(1, fresh_cpu_budget(interactive=True))
    looks = 2 * max(4, workers)
    turn = 2.0 * math.pi * (np.arange(looks) + 0.3) / looks
    # Every other one from above, where the radar sees more of the skin.
    up = np.radians(20.0) * (np.arange(looks) % 2)
    around = np.stack([np.sin(up), np.cos(up) * np.sin(turn), np.cos(up) * np.cos(turn)], axis=1)

    def spent(directions, count):
        band = np.linspace(40.0, 50.0, count) * C0 / shape.extent / 1e9
        begun = time.perf_counter()
        body.fields(directions, band, impedance=np.full(count, 0.5 + 0.5j) if coated else None,
                    looks_at_once=1, workers=workers, cancel_check=cancel_check)
        return time.perf_counter() - begun

    few, many = _TRIED
    # Without a look, only what each frequency needs once.
    once = spent(around[:0], many) / many
    first, last = (max(0.0, spent(around, count) - count * once) / looks for count in _TRIED)
    more = max(0.0, last - first) / (many - few)
    return Speed(start, once, max(0.0, first - few * more), more)
