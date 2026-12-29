"""How long the estimate of a body from its mesh takes, told before it starts."""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from GRIM_Backend.po.calculation.look_workers import WORTH_SECONDS
from ghost_backend.assembly.line_expansion import C0

_LOOKS = 8          # that are timed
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
    """Seconds that an estimate takes on one processor of this computer, which has ``cores``."""

    start: float
    frequency: float
    look: float
    look_and_frequency: float
    cores: int = 1

    def seconds(self, looks, frequencies):
        """How long the run takes, with all of them."""
        alone = looks * (self.look + frequencies * self.look_and_frequency)
        # Threads take turns for the most part. Processes do not, and start in about a second.
        spent = alone / min(self.cores, 1.5)
        if spent > WORTH_SECONDS:
            spent = min(spent, 1.0 + alone / self.cores)
        return self.start + frequencies * self.frequency + spent


def shape_of(mesh_cad, *, cancel_check=None):
    """The shape that an estimate makes of a mesh, in the units of the mesh."""
    from GRIM_Backend.geometry.frames import to_axis_frame
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape

    return MeshShape(to_axis_frame(np.array(mesh_cad, float)), cancel_check=cancel_check)


def _band(shape):
    """The frequencies, in GHz, that are timed."""
    return np.linspace(40.0, 50.0, _TRIED[-1]) * C0 / shape.extent / 1e9


def tried_edges(shape, cancel_check=None):
    """The edges of a shape for the trial looks, and how many seconds it takes to find them."""
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody

    body = MeshBody(shape, bounces=1, cancel_check=cancel_check)
    begun = time.perf_counter()
    return body.edges_at(_band(shape), cancel_check), time.perf_counter() - begun


def measured_speed(shape, *, coated=False, bounces=None, edges=None, cancel_check=None):
    """Try some looks around a shape, in bare metal or ``coated`` all over, with this many
    ``bounces`` (None: all). Neither its units nor the frequencies matter for this. ``edges`` is what
    ``tried_edges`` returns, if that is known."""
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody
    from ghost_backend.execution.options import fresh_cpu_budget, physical_core_count

    edges, search = edges or tried_edges(shape, cancel_check)
    begun = time.perf_counter()
    body = MeshBody(shape, bounces=bounces, cancel_check=cancel_check)
    start = time.perf_counter() - begun + search
    turn = 2.0 * math.pi * (np.arange(_LOOKS) + 0.3) / _LOOKS
    # Every other one from above, where the radar sees more of the skin.
    up = np.radians(20.0) * (np.arange(_LOOKS) % 2)
    around = np.stack([np.sin(up), np.cos(up) * np.sin(turn), np.cos(up) * np.cos(turn)], axis=1)

    def spent(directions, count):
        begun, some = time.perf_counter(), edges._replace(rungs=edges.rungs[:, :count])
        body.fields(directions, _band(shape)[:count], edges=some, workers=1, cancel_check=cancel_check,
                    impedance=np.full(count, 0.5 + 0.5j) if coated else None)
        return time.perf_counter() - begun

    few, many = _TRIED
    # Without a look, only what each frequency needs once.
    once = spent(around[:0], many) / many
    first, last = (max(0.0, spent(around, count) - count * once) / _LOOKS for count in _TRIED)
    more = max(0.0, last - first) / (many - few)
    return Speed(start, once, max(0.0, first - few * more), more,
                 max(1, min(fresh_cpu_budget(interactive=True), physical_core_count())))
