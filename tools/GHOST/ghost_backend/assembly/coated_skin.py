"""What a coated metal skin returns: reflection, induced currents, sharp edges.

The coating is its surface impedance over frequency, for its outer side, as FREDDY
exports it for a stack on metal and as GHOST's solvers read it. The impedance is the
same at every angle of incidence. Time runs as exp(+j*omega*t).
See "Body estimate from a mesh" in NUMERICAL_METHODS.md.
"""
import math

import numpy as np

from ghost_backend.assembly.line_expansion import C0

ETA0 = 376.730313668
# Nearer than this to perfect metal, or its opposite, the numbers no longer change.
_FLOOR = 1e-4
# But for a look that runs along the metal, where even so little keeps the wave off it.
_METAL, _OFF_THE_METAL = 1e-6, 1e-3
# Edge table: wedge angles, and looks in each of the three ranges in which the radar
# sees one face, both, or the other.
_WEDGE_ANGLES = 40
_LOOKS = 49
# Points and upper limit of the integral in Maliuzhinets' function.
_NODES = 80
_LIMIT = 26.0


def skin_impedance(path, frequencies_ghz):
    """Surface impedance over that of free space at each frequency, from a CSV file."""
    from ghost_backend.twod.geometry import _load_impedance_csv

    table = _load_impedance_csv(str(path))
    low, high = float(table.freqs_ghz[0]), float(table.freqs_ghz[-1])
    wanted = np.asarray(frequencies_ghz, float)
    slack = 1e-9 * high
    if wanted.min() < low - slack or wanted.max() > high + slack:
        raise ValueError(
            f"The coating file covers {low:g} to {high:g} GHz. The estimate needs "
            f"{wanted.min():g} to {wanted.max():g} GHz.")
    return np.array([table.sample(frequency) for frequency in np.clip(wanted, low, high)]) / ETA0


def bounded(impedance):
    """Impedance kept off zero and infinity, where the formulas divide by it."""
    impedance = np.asarray(impedance, complex)
    size = np.abs(impedance)
    kept = np.clip(size, _FLOOR, 1.0 / _FLOOR)
    return np.where(size > 0.0, impedance / np.where(size > 0.0, size, 1.0), 1.0) * kept


def guided_wave_warning(impedance, frequencies_ghz, length, coating="The coating"):
    """What to say when a wave can run along the skin and come back, else None.

    A skin that stores energy and absorbs little holds such a wave. In exact solutions of
    round bodies it raised nose-on looks by 4 to 25 dB while the way there and back cost
    it less than about 30 dB.
    """
    k = 2.0 * math.pi * np.asarray(frequencies_ghz, float) * 1e9 / C0
    found = np.zeros(k.shape, bool)
    for hold in (impedance, 1.0 / impedance):
        loss = 40.0 / math.log(10.0) * k * length * np.abs(np.sqrt(1.0 - hold * hold).imag)
        found |= (hold.imag > 0.01) & (loss < 30.0)
    if not found.any():
        return None
    reached = np.asarray(frequencies_ghz, float)[found]
    span = f"{reached[0]:g}" if len(reached) == 1 else f"{reached[0]:g} to {reached[-1]:g}"
    return (
        f"{coating} absorbs little at {span} GHz, so a wave can run along the skin and come "
        "back. The estimate leaves that out: looks along the skin, such as nose-on, can read 5 "
        "to 25 dB too low there.")


def reflection(impedance, cosine):
    """Reflected field, across and within the plane of incidence, relative to metal."""
    return ((1.0 - impedance * cosine) / (1.0 + impedance * cosine),
            (cosine - impedance) / (cosine + impedance))


def facet_return(impedance, cosine, across_v, across_h):
    """(VV, HH, VH) that a flat piece returns, relative to metal.

    ``across_v`` and ``across_h`` are the parts of V and H across the plane of incidence.
    """
    across, within = reflection(impedance, cosine)
    more = across - within
    return within + more * across_v ** 2, within + more * across_h ** 2, more * across_v * across_h


def plane_of_incidence(normals, look, vertical, horizontal):
    """Parts of V and H across the plane that holds the normal and the look."""
    across = np.cross(normals, look)
    size = np.linalg.norm(across, axis=1)
    # Straight on there is no such plane, and both polarizations return the same.
    across /= np.maximum(size, 1e-12)[:, None]
    return across @ vertical, across @ horizontal


def reflect(carried, ray, normal, impedance):
    """Fields (tube, frequency, polarization, xyz) after reflection of rays at the skin.

    ``impedance`` is that of the skin that each tube meets, (tube, frequency).
    """
    side = np.cross(ray, normal)
    side /= np.maximum(np.linalg.norm(side, axis=1), 1e-12)[:, None]
    cosine = np.maximum(-np.einsum("ij,ij->i", ray, normal), 1e-9)
    across, within = reflection(impedance, cosine[:, None])
    metal = -carried + 2.0 * np.einsum("nfpj,nj->nfp", carried, normal)[..., None] * normal[:, None, None]
    return (within[:, :, None, None] * metal
            + (within - across)[:, :, None, None]
            * np.einsum("nfpj,nj->nfp", carried, side)[..., None] * side[:, None, None])


def current_field(carried, ray, plane, impedance, look, receive):
    """Field (tube, frequency, receive, sent) toward ``look`` of the electric and
    magnetic currents that the rays excite, per area of skin; metal gives
    ``toward * (ray . e) - facing * (carried . e)`` as in ``_Bounces._radiate``."""
    back = reflect(carried, ray, plane, impedance)
    turned = ray - 2.0 * np.einsum("ij,ij->i", ray, plane)[:, None] * plane
    magnetic = np.cross(ray[:, None, None], carried) + np.cross(turned[:, None, None], back)
    electric = np.cross(plane[:, None, None], magnetic)
    magnetic = np.cross(carried + back, plane[:, None, None])
    return 0.5 * np.stack([electric @ unit + magnetic @ np.cross(look, unit)
                           for unit in receive], axis=2)


def wedge_diffraction(angle, look, sine, other=None):
    """Backscatter of a wedge for each (look, sine).

    Maliuzhinets' exact solution. ``sine`` is the impedance for the magnetic field along
    the edge, and its inverse for the electric field, on the face from which ``look`` is
    measured. ``other`` is the same for the other face, without it the skin is one. Same
    scale as ``mesh_estimate._fringe``, but the whole diffraction.
    """
    half, order, quarter = 0.5 * angle, math.pi / angle, 0.5 * math.pi
    first = np.arcsin(np.asarray(sine, complex))
    second = first if other is None else np.arcsin(np.asarray(other, complex))
    shift = np.stack([half + quarter - second, half - quarter + second,
                      -half - quarter + first, -half + quarter - first])
    middle = look - half
    s, weight = np.polynomial.legendre.leggauss(_NODES)
    s = _LIMIT * 0.5 * (s + 1.0)
    weight = -0.25 * 0.5 * _LIMIT * weight / (s * np.cosh(quarter * s) * np.sinh(angle * s))

    def product(w):
        # Four of Maliuzhinets' functions. Their integral holds up to 2*half on either
        # side of zero; a step of 4*half brings the rest there.
        argument = w[:, None, None] + shift
        step = (argument.real > angle).astype(int) - (argument.real < -angle)
        grow, total = np.exp(w[:, None] * s), np.zeros(argument.shape[::2], complex)
        for turn in np.unique(step):
            power = np.exp((shift - 2.0 * angle * turn)[..., None] * s)
            value = (np.tensordot(grow, power * weight, (1, 2))
                     + np.tensordot(1.0 / grow, weight / power, (1, 2)) - 2.0 * weight.sum())
            if turn:
                value = value - turn * np.log(np.tan(
                    0.5 * (argument - turn * angle + quarter)))
            total += np.where(step == turn, value, 0.0).sum(axis=1)
        return total

    def pole(w):
        return (order * np.cos(order * middle)
                / (np.sin(order * w) - np.sin(order * middle)))[:, None]

    there = product(middle)
    return (np.exp(product(middle - math.pi) - there) * pole(middle - math.pi)
            - np.exp(product(middle + math.pi) - there) * pole(middle + math.pi))


def _edge_parts(angle, look):
    """Diffraction of a metal wedge: its direct part, and that of each face less the
    share that physical optics holds already."""
    n = angle / math.pi
    for pole in (0.5 * math.pi, angle - 0.5 * math.pi):
        look = np.where(np.abs(look - pole) < 1e-5, pole + 2e-5, look)

    def cot(x):
        return np.cos(x) / np.sin(x)

    first = 0.5 / n * cot((0.5 * math.pi - look) / n)
    second = 0.5 / n * cot((0.5 * math.pi + look) / n)
    return (-cot(0.5 * math.pi / n) / n,
            first, np.where(look < math.pi, -0.5 * np.tan(look), 0.0),
            second, np.where(angle - look < math.pi, -0.5 * np.tan(angle - look), 0.0))


class CoatedEdges:
    """Edge diffraction of the skin at each frequency, for wedge angles within a range.

    ``impedance`` holds that of the first and of the second face, (face, frequency), as from
    ``bounded``, or zeros for bare metal on the second. At an angle of pi the two meet in one
    plane, and the line where they do is the edge.
    """

    def __init__(self, angles, impedance, cancel_check=None):
        self.impedance = np.asarray(impedance, complex)
        metal = self.impedance == 0.0
        sides = np.where(metal, _METAL, self.impedance)
        angles = np.round(np.asarray(angles, float), 3)
        self.angles = np.unique(angles)
        if len(self.angles) > _WEDGE_ANGLES:
            self.angles = np.linspace(self.angles[0], self.angles[-1], _WEDGE_ANGLES)
        # Looks lie closer together near each face, where the return changes fastest.
        self.step = np.linspace(0.0, 1.0, _LOOKS)
        share = 0.5 - 0.5 * np.cos(math.pi * self.step)
        count = sides.shape[1]
        self.table = np.zeros((len(self.angles), 3 * _LOOKS, count, 2), complex)
        for row, angle in enumerate(self.angles):
            if cancel_check is not None and cancel_check():
                raise InterruptedError("Mesh estimate canceled; existing file kept.")
            stops = np.array([0.0, angle - math.pi, math.pi, angle])
            look = (stops[:-1, None] + np.diff(stops)[:, None] * share).ravel()
            for pole in (0.5 * math.pi, angle - 0.5 * math.pi):
                look = np.where(np.abs(look - pole) < 1e-3, pole + 1e-3, look)
            if metal[1].any():
                look = np.minimum(look, angle - _OFF_THE_METAL)
            direct, first, _, second, _ = _edge_parts(angle, look)
            exact = wedge_diffraction(angle, look, *np.concatenate([1.0 / sides, sides], axis=1))
            one, two = (reflection(side, np.maximum(np.abs(np.sin(turn)), 1e-9)[:, None])
                        for side, turn in zip(self.impedance, (look, angle - look)))
            first, second = first[:, None], second[:, None]
            self.table[row, ..., 0] = exact[:, :count] - (
                direct + first * one[0] + second * two[0])
            self.table[row, ..., 1] = exact[:, count:] - (
                direct - first * one[1] - second * two[1])

    def correction(self, angle, look):
        """What the exact wedge adds to the sum of the parts: (edge, frequency, 2)."""
        if not len(angle):          # a ball or a flat plate has no edges to look up
            return np.zeros((0,) + self.table.shape[2:], complex)
        row = np.clip(np.interp(angle, self.angles, np.arange(len(self.angles))),
                      0.0, len(self.angles) - 1.0)
        low = np.minimum(row.astype(int), max(0, len(self.angles) - 2))
        part = np.where(look < angle - math.pi, 0, np.where(look <= math.pi, 1, 2))
        begin = np.choose(part, (np.zeros_like(angle), angle - math.pi, np.full_like(angle, math.pi)))
        width = np.choose(part, (angle - math.pi, 2.0 * math.pi - angle, angle - math.pi))
        share = np.clip((look - begin) / np.maximum(width, 1e-9), 0.0, 1.0)
        at = np.arccos(1.0 - 2.0 * share) / math.pi * (_LOOKS - 1)
        left = np.minimum(at.astype(int), _LOOKS - 2)
        up, right = (row - low)[:, None, None], (at - left)[:, None, None]
        left = left + part * _LOOKS
        high = np.minimum(low + 1, len(self.angles) - 1)
        return ((1 - up) * ((1 - right) * self.table[low, left] + right * self.table[low, left + 1])
                + up * ((1 - right) * self.table[high, left] + right * self.table[high, left + 1]))

    def strength(self, angle, across, slant, faces, along, look, vertical, horizontal):
        """(VV, HH, VH) coefficient, less physical optics: (edge, frequency, 3)."""
        direct, first, first_seen, second, second_seen = _edge_parts(angle, across)
        exact = self.correction(angle, across)
        along_v, along_h = along @ vertical, along @ horizontal
        transverse = np.maximum(1.0 - slant * slant, 1e-9)
        electric = (direct[:, None] + exact[..., 0]) / transverse[:, None]
        magnetic = (direct[:, None] + exact[..., 1]) / transverse[:, None]
        vv, hh, vh = ((one * two)[:, None] for one, two in (
            (along_v, along_v), (along_h, along_h), (along_v, along_h)))
        total = np.stack([electric * vv - magnetic * hh, electric * hh - magnetic * vv,
                          (electric + magnetic) * vh], axis=2)
        for impedance, normals, mirrored in zip(
                self.impedance, faces.swapaxes(0, 1), (first + first_seen, second + second_seen)):
            cosine = np.maximum(np.abs(normals @ look), 1e-9)
            parts = plane_of_incidence(normals, look, vertical, horizontal)
            total += mirrored[:, None, None] * np.stack(facet_return(
                impedance, cosine[:, None], parts[0][:, None], parts[1][:, None]), axis=2)
        return total
