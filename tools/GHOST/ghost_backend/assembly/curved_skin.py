"""What a part that was solved in an endless flat skin returns from a skin that bends.

The part answers the field at its place, on the way in and on the way out. High above its skin that field is
the one of a flat skin. From about ``(k R / 2) ** (-1/3)`` radians above the horizon down, a skin of
radius R gives another one: V. A. Fock's field for a convex surface with a surface impedance ("Diffraction of
radio waves around the earth's surface", 1945). On metal V falls to half its strength along the skin, and H,
which a flat skin shorts out there, stays. Around a slim nose, and at a slant to a tube, the wave comes in from
more than one side: see ``FlatSkin.bent`` and ``FlatSkin.on_bent_skin``. Checked against exact cylinders of 0.16
wavelengths radius and more, and against the currents of GHOST's round-body solver on noses with tubes.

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
_STRAIGHT = 0.02        # of the largest bend: a least one below that is that of a tube, whose ends fall away
_SLIM = 2.0             # k times the turn of the skin ahead over its bend across, up to which metal's V loses nothing
_WEAK = 0.03            # of the most that the skin lets a part return. Below, its own pattern doesn't show.
_METAL = np.zeros(len(ELEVATIONS), complex).tobytes()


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

    The first row of ``skin_bends`` holds distances. Each other row is for one direction, evenly spaced and turning from
    the part's x toward its y: the bend of the circle that falls as far below the tangent plane at that distance.
    The last column is no distance. It holds the angle of the first direction in degrees, and for each direction
    the ``blunt`` of ``FlatSkin.bent``.
    """
    distance, bend = skin_bends[0, :-1], skin_bends[1:, :-1]
    ahead = distance / settling_way(bend, wavenumber) - 1.0
    past = ahead >= 0.0
    step = np.argmax(past, axis=1)
    row = np.arange(len(bend))
    before = np.maximum(step - 1, 0)
    share = np.where(step > 0, ahead[row, before] / np.minimum(ahead[row, before] - ahead[row, step], -1e-300), 1.0)
    return np.where(past.any(axis=1), bend[row, before] + share * (bend[row, step] - bend[row, before]), 0.0)


def toward_look(bends, around):
    """For these directions (radians from the part's x toward its y): the bend, the twist, and the twist squared over the bend.

    ``bends`` are those of evenly spaced directions. On a smooth skin they go with the cosine and sine of twice the
    angle, and half their slope is the twist. A tube or a cone is straight along its length, though its ends count as a
    slight bend there. So the last value takes a least bend of up to ``_STRAIGHT`` of the largest for none.
    """
    count = len(bends)
    step = 2.0 * math.pi / count
    place = around / step
    first = np.floor(place).astype(int)
    share = place - first
    most = bends.max() / math.cos(0.5 * step) ** 2
    bend, twist, more = np.zeros((3, len(around)))
    for middle, weight in ((first, 1.0 - share), (first + 1, share)):
        turn = 2.0 * step * (place - middle)
        before, here, after = (bends[(middle + side) % count] for side in (-1, 0, 1))
        rise = 0.5 * (after - before) / math.sin(2.0 * step)
        bow = (0.5 * (after + before) - here) / (1.0 - math.cos(2.0 * step))
        there = np.maximum(here + rise * np.sin(turn) + bow * (1.0 - np.cos(turn)), 0.0)
        mean, swing = here + bow, np.hypot(rise, bow)
        largest = np.minimum(mean + swing, most)
        least = np.maximum(mean - swing - _STRAIGHT * largest, 0.0)
        bend += weight * there
        twist += weight * (rise * np.cos(turn) + bow * np.sin(turn))
        more += weight * (1.0 - np.minimum(least / np.maximum(there, 1e-300), 1.0)) * np.maximum(largest - there, 0.0)
    # Beside an edge or a fin the bends follow no such law. The twist is never more than the other two allow.
    limit = np.sqrt(bend * more)
    return bend, np.clip(twist, -limit, limit), more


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

    def bent(self, rise, bend, blunt=np.inf):
        """V and H on the bent skin, and V over that of metal: how much of metal's wave a coating leaves.

        ``blunt`` is the turn of the skin ahead, in radians, over its bend across the way. Around a slim nose the wave
        closes in from the sides, which makes up for some or all of what V loses by the bend. A coating weakens both.
        """
        large = np.clip(np.cbrt(0.5 * self.wavenumber / np.maximum(bend, 1e-12)), _SHARPEST, _FLATTEST)
        near = large * rise
        i, j = np.log(large / _SHARPEST) / math.log(_FLATTEST / _SHARPEST) * (len(self.large) - 1), near / _LIT * (len(self.near) - 1)
        i0, j0 = np.minimum(i.astype(int), len(self.large) - 2), np.minimum(j.astype(int), len(self.near) - 2)
        i, j = i - i0, np.minimum(j - j0, 1.0)
        share = np.where(bend > 0.0, np.clip((_LIT - near) / _FADE, 0.0, 1.0), 0.0)
        v, h, metal = (
            share * ((1.0 - i) * ((1.0 - j) * table[i0, j0] + j * table[i0, j0 + 1])
                     + i * ((1.0 - j) * table[i0 + 1, j0] + j * table[i0 + 1, j0 + 1])) + (1.0 - share) * flat
            for table, flat in zip((*self._tables, _table(_METAL, 0)), (self.flat(0, rise), self.flat(1, rise), 2.0)))
        slim = np.maximum(1.0 - _SLIM / (self.wavenumber * np.maximum(blunt, 1e-9)), 0.0)
        return v * (slim * metal + (1.0 - slim) * 2.0) / metal, h, v / metal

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

    def on_bent_skin(self, fields, elevation_deg, bend, twist, more, blunt, field_at):
        """What the bent skin adds to ``fields``, the flat skin's response by (first, second): V (0) or H (1) in and out.

        ``field_at(first, second, looks, elevation)`` is that of the flat skin at the azimuths of these looks. Where
        the flat skin all but shorts the part out, what it would return is taken from a little higher.
        Straight above, a look comes from no side, so that no direction's bend is the right one.
        """
        # A wave whose way along the skin twists meets one that bends more, and V and H mix: P. H. Pathak, N. Wang,
        # W. D. Burnside and R. G. Kouyoumjian, "A uniform GTD solution for the radiation from sources on a convex surface",
        # 1981, for metal. What mixes on a coating is weaker by as much as V is.
        changed = {key: np.zeros(np.shape(elevation_deg), complex) for key in ((0, 0), (1, 1), (0, 1))}
        rise = np.sin(np.radians(elevation_deg))
        bend = bend + rise ** 2 * more
        looks = np.flatnonzero((bend > 0.0) & (elevation_deg < 90.0))
        near = np.cbrt(0.5 * self.wavenumber / np.maximum(bend[looks], 1e-12)) * rise[looks] < _LIT
        looks = looks[near]
        if not len(looks):
            return changed
        elevation_deg, bend, rise, twist, more, blunt = (values[looks] for values in (elevation_deg, bend, rise, twist, more, blunt))
        fade = np.clip((90.0 - elevation_deg) / (90.0 - _STEEP), 0.0, 1.0)
        flat = [self.flat(channel, rise) for channel in range(2)]
        *bent, left = self.bent(rise, bend, blunt)
        # What the bend adds to H along the way, less what it adds to H across it. A flat skin mixes nothing.
        beside = (bent[1] - flat[1]) - rise * (bent[0] - flat[0])
        beside = left * beside / bend
        own, mixed = rise * more * beside, twist * beside
        field = {(0, 0): bent[0] + own, (1, 1): bent[1] - rise * own,       # (kind of field, polarization of the wave)
                 (0, 1): -mixed, (1, 0): -rise * mixed}
        parts = {}
        for (first, second), alone in fields.items():
            least = self.shows_from(first, second)
            low = elevation_deg < least
            part = np.zeros(len(looks), complex)
            part[~low] = alone[looks[~low]] / (flat[first] * flat[second])[~low]
            if low.any():
                part[low] = field_at(first, second, looks[low], least) / self._shown[first, second][1]
            parts[first, second] = part
            changed[first, second][looks] -= part * flat[first] * flat[second]
        for (first, second), part in parts.items():
            for one, other in changed:
                both = field[first, one] * field[second, other]
                if first != second:
                    both = both + field[second, one] * field[first, other]
                changed[one, other][looks] += part * both
        for values in changed.values():
            values[looks] *= fade
        return changed
