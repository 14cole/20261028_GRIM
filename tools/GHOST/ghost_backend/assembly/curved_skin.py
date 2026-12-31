"""What a part that was solved in an endless flat skin returns from a skin that bends.

The part answers the field at its place, on the way in and on the way out. High above its skin that field is
the one of a flat skin. From about ``(k R / 2) ** (-1/3)`` radians above the horizon down, a skin of
radius R gives another one: V. A. Fock's field for a convex surface with a surface impedance ("Diffraction of
radio waves around the earth's surface", 1945). On metal V falls to half its strength along the skin, and H,
which a flat skin shorts out there, stays. Checked against exact cylinders of 0.16 wavelengths radius and more.

Fields are exp(+jwt), over the one that arrives. ``rise`` is the sine of the look's height above the skin.
"""
from functools import lru_cache
import json
import math

import numpy as np
from scipy.special import airy

ELEVATIONS = np.linspace(0.0, 90.0, 10)     # degrees above the skin at which a file holds its impedance
REACH = 0.4             # share of the way (2 R**2 / k) ** (1/3) that settles the field, over which the bend counts
_LIT = 2.5              # k R / 2 to the third, times rise, from which a skin is as good as flat
_FADE = 0.6             # the last part before, where one goes over into the other
_SHARPEST, _FLATTEST = 0.5, 1000.0          # (k R / 2) ** (1/3)
_STEEP = 60.0           # degrees above the skin from which the correction fades, to nothing straight above
_WEAK = 0.03            # of the most that the skin lets a part return. Below, its own pattern doesn't show.


def flat_skin_json(frequencies_ghz, impedances) -> 'str':
    """For a file: the skin's impedance over that of free space, for each frequency a row of (V, H) per elevation."""
    return json.dumps(dict(
        frequencies_ghz=[float(value) for value in frequencies_ghz], elevations_deg=ELEVATIONS.tolist(),
        impedance_vv_hh=[[[[float(z.real), float(z.imag)] for z in pair] for pair in rows] for rows in impedances]))


def read_flat_skin(text, frequencies_ghz):
    """The impedances of ``flat_skin_json`` at these frequencies: (elevation, frequency, V and H). None without them."""
    held = json.loads(str(text))
    known = np.asarray(held["frequencies_ghz"], float)
    columns = [np.flatnonzero(np.abs(known - value) <= 1e-6) for value in frequencies_ghz]
    if not all(len(column) for column in columns) or not np.allclose(held["elevations_deg"], ELEVATIONS):
        return None
    values = np.asarray(held["impedance_vv_hh"], float)[[int(column[0]) for column in columns]]
    return np.moveaxis(values[..., 0] + 1j * values[..., 1], 0, 1)


def settling_way(bend, wavenumber):
    """How far toward the radar the skin's bend counts, for bends in 1/m."""
    return REACH * np.cbrt(2.0 / (wavenumber * np.maximum(bend, 1e-12) ** 2))


def bends_at(skin_bends, wavenumber):
    """The bend (1/R) that counts toward each direction.

    The first row of ``skin_bends`` holds distances. Each other row is for one direction, evenly spaced from
    the part's x toward its y: the bend of the circle that falls as far below the tangent plane at that distance.
    """
    distance, bend = skin_bends[0], skin_bends[1:]
    ahead = distance / settling_way(bend, wavenumber) - 1.0
    past = ahead >= 0.0
    step = np.argmax(past, axis=1)
    row = np.arange(len(bend))
    before = np.maximum(step - 1, 0)
    share = np.where(step > 0, ahead[row, before] / np.minimum(ahead[row, before] - ahead[row, step], -1e-300), 1.0)
    return np.where(past.any(axis=1), bend[row, before] + share * (bend[row, step] - bend[row, before]), 0.0)


def _contour():
    """Points and weights of Fock's integral, from infinity along 120 degrees to 0 and along the real axis."""
    turn, places, weights = np.exp(2j * np.pi / 3.0), [], []
    for count, start, end in ((120, 18.0 * turn, 0.0), (60, 0.0, 9.0)):
        x, w = np.polynomial.legendre.leggauss(count)
        places.append(start + (end - start) * 0.5 * (x + 1.0))
        weights.append(0.5 * (end - start) * w)
    places, weights = np.concatenate(places), np.concatenate(weights)
    ai, slope_ai, bi, slope_bi = airy(places)
    return places, weights / math.pi, bi + 1j * ai, slope_bi + 1j * slope_ai


def _weights(impedance, channel, rise):
    """How the field's slope and the field itself enter the skin's condition, both without a division by zero on metal."""
    at = np.sin(np.radians(ELEVATIONS)) ** 2
    z = np.interp(rise ** 2, at, impedance.real) + 1j * np.interp(rise ** 2, at, impedance.imag)
    return (np.ones_like(z), z) if channel == 0 else (z, np.ones_like(z))


@lru_cache(maxsize=256)
def _table(impedance, channel):
    """Fock's field over (k R / 2) ** (1/3) and that times rise. Metal has one for all frequencies."""
    large, near = np.geomspace(_SHARPEST, _FLATTEST, 60)[:, None], np.linspace(0.0, _LIT, 51)
    places, weights, wave, slope = _contour()
    along, across = _weights(np.frombuffer(impedance, complex), channel, np.minimum(near / large, 1.0))
    below = along.conj()[..., None] * slope - 1j * (large * across.conj())[..., None] * wave
    arriving = np.exp(-1j * near[:, None] * places) * weights
    return ((arriving / below).sum(axis=-1) * np.exp(-1j * near ** 3 / 3.0)).conj()


class FlatSkin:
    """The field on one skin at one frequency, flat or bent. ``impedance`` has a row of (V, H) for each of ELEVATIONS."""

    def __init__(self, impedance, wavenumber):
        self.impedance, self.wavenumber = np.asarray(impedance, complex), float(wavenumber)
        self.large, self.near = np.geomspace(_SHARPEST, _FLATTEST, 60), np.linspace(0.0, _LIT, 51)
        self._tables, self._shown = [_table(self.impedance[:, channel].tobytes(), channel) for channel in range(2)], {}

    def flat(self, channel, rise):
        """Of V (0) or H (1). H is over the skin's impedance, so that metal has one, too."""
        along, across = _weights(self.impedance[:, channel], channel, rise)
        below = along * rise + across
        return 2.0 * rise / np.where(below == 0.0, 1.0, below) if channel else np.where(
            below == 0.0, 2.0, 2.0 * rise / np.where(below == 0.0, 1.0, below))

    def bent(self, channel, rise, bend):
        flat = self.flat(channel, rise)
        large = np.clip(np.cbrt(0.5 * self.wavenumber / np.maximum(bend, 1e-12)), _SHARPEST, _FLATTEST)
        near = large * rise
        i, j = np.log(large / _SHARPEST) / math.log(_FLATTEST / _SHARPEST) * (len(self.large) - 1), near / _LIT * (len(self.near) - 1)
        i0, j0 = np.minimum(i.astype(int), len(self.large) - 2), np.minimum(j.astype(int), len(self.near) - 2)
        i, j, table = i - i0, np.minimum(j - j0, 1.0), self._tables[channel]
        round_one = ((1.0 - i) * ((1.0 - j) * table[i0, j0] + j * table[i0, j0 + 1])
                     + i * ((1.0 - j) * table[i0 + 1, j0] + j * table[i0 + 1, j0 + 1]))
        share = np.where(bend > 0.0, np.clip((_LIT - near) / _FADE, 0.0, 1.0), 0.0)
        return share * round_one + (1.0 - share) * flat

    def shows_from(self, first, second):
        """The lowest elevation in degrees from which up a flat skin lets the part's own pattern show."""
        if (first, second) not in self._shown:
            elevations = np.linspace(0.0, 90.0, 361)
            rise = np.sin(np.radians(elevations))
            strength = np.abs(self.flat(first, rise) * self.flat(second, rise))
            weak = np.flatnonzero(strength < _WEAK * strength.max())
            least = 0.0 if not len(weak) else float(elevations[min(weak[-1] + 1, len(elevations) - 1)])
            up = np.sin(np.radians([least]))
            self._shown[first, second] = least, complex((self.flat(first, up) * self.flat(second, up))[0])
        return self._shown[first, second][0]

    def on_bent_skin(self, fields, elevation_deg, bend, field_at):
        """What the bent skin adds to ``fields``, the flat skin's response by (first, second): V (0) or H (1) in and out.

        ``field_at(first, second, looks, elevation)`` is that of the flat skin at the azimuths of these looks. Where
        the flat skin all but shorts the part out, what it would return is taken from a little higher.
        Straight above, a look comes from no side, so that no direction's bend is the right one.
        """
        changed = {key: np.zeros(np.shape(elevation_deg), complex) for key in fields}
        looks = np.flatnonzero((bend > 0.0) & (elevation_deg < 90.0))
        elevation_deg, bend = elevation_deg[looks], bend[looks]
        rise = np.sin(np.radians(elevation_deg))
        near = np.cbrt(0.5 * self.wavenumber / np.maximum(bend, 1e-12)) * rise < _LIT
        looks, elevation_deg, bend, rise = looks[near], elevation_deg[near], bend[near], rise[near]
        if not len(looks):
            return changed
        fade = np.clip((90.0 - elevation_deg) / (90.0 - _STEEP), 0.0, 1.0)
        flat, bent = ([of(channel, *more) for channel in range(2)]
                      for of, more in ((self.flat, (rise,)), (self.bent, (rise, bend))))
        for (first, second), field in fields.items():
            field = field[looks]
            least = self.shows_from(first, second)
            low = elevation_deg < least
            both = flat[first] * flat[second]
            part = np.zeros(field.shape, complex)
            part[~low] = field[~low] / both[~low]
            if low.any():
                part[low] = field_at(first, second, looks[low], least) / self._shown[first, second][1]
            changed[first, second][looks] = part * (bent[first] * bent[second] - both) * fade
        return changed
