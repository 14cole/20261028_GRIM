"""What to know before a body is estimated from its mesh: angle steps and run time.

The field of a body that is ``D`` wide across the look has lobes no narrower than half a
wavelength over ``D``. Steps up to that follow it. See "Body estimate from a mesh" in
NUMERICAL_METHODS.md.
"""
from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from ghost_backend.assembly.line_expansion import C0

# Each of them, and a tenth of it and so on, divides 360.
_STEPS = (9.0, 8.0, 7.5, 6.0, 5.0, 4.0, 3.0, 2.5, 2.0, 1.5, 1.0)
_FEW = 8            # fewer azimuths than this are single looks, not a sweep
_TOO_COARSE = 1.5   # lobes per step from which averages go wrong too
_TRIED = (1, 17)    # numbers of frequencies that are timed


def horizontal_width(mesh_cad):
    """The largest distance across a mesh seen from above, in its own units."""
    flat = np.asarray(mesh_cad, float).reshape(-1, 3)[:, :2]
    turns = np.radians(np.arange(0.0, 180.0, 5.0))      # good to 0.1%
    return max(float(np.ptp(flat @ way)) for way in np.stack([np.cos(turns), np.sin(turns)], 1))


def azimuth_lobe_deg(width_m, frequencies_ghz, elevations_deg=(0.0,)):
    """The narrowest lobe over azimuth that a body this wide can have; inf from straight above."""
    seen = width_m * float(np.max(np.cos(np.radians(np.asarray(elevations_deg, float)))))
    wavelength = C0 / (float(np.max(frequencies_ghz)) * 1e9)
    return math.degrees(wavelength / (2.0 * seen)) if seen > 1e-9 * width_m else math.inf


def advised_step_deg(lobe_deg):
    """The largest round step within a lobe that closes a full turn; 5 at most."""
    lobe_deg, tenth = min(5.0, lobe_deg) * (1.0 + 1e-9), 0
    while True:
        for step in _STEPS:
            if step / 10.0 ** tenth <= lobe_deg:
                return round(step / 10.0 ** tenth, tenth + 1)
        tenth += 1


def sweep_step_deg(azimuths_deg):
    """The usual spacing of a sweep over azimuth; 0 for a few single looks."""
    looks = np.asarray(azimuths_deg, float).ravel()
    return float(np.median(np.diff(looks))) if len(looks) >= _FEW else 0.0


def is_too_coarse(step_deg, lobe_deg):
    """Whether averages over a sweep go wrong too, not only its peaks."""
    return step_deg > _TOO_COARSE * lobe_deg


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
    from ghost_backend.assembly.mesh_estimate import MeshShape
    from ghost_backend.geometry.frames import to_axis_frame

    return MeshShape(to_axis_frame(np.array(mesh_cad, float)), cancel_check=cancel_check)


def measured_speed(shape, *, coated=False, bounces=None, cancel_check=None):
    """Try some looks around a shape, in bare metal or ``coated`` all over, with this many
    ``bounces`` (None: all). Neither its units nor the frequencies matter for this."""
    from ghost_backend.assembly.mesh_estimate import MeshBody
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
