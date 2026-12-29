"""Causality check and Debye/Lorentz fits for measured ε and μ.

Frequencies are GHz and values follow e^(+jωt): loss is a negative imaginary
part. A passive, causal property obeys the Kramers-Kronig relation

    ε'(f) = c + (2/π) P∫ x L(x)/(x² - f²) dx,   L = -Im ε >= 0,

with c >= 1 for permittivity. Measured data cover one band, so the integral
is never complete. Treating the missing part as zero would reject good data.
Here the loss outside the band is any non-negative curve, so a mismatch
means that no passive, causal material has these values, unless a feature lies
between the rows: the loss is taken as straight lines from row to row.

This module is Qt-free. It needs NumPy and SciPy.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math

import numpy as np
from scipy.optimize import least_squares, nnls

from .compute import EPS0, MaterialTable

EPSILON, MU = 'epsilon', 'mu'
SYMBOLS = {EPSILON: 'ε', MU: 'μ'}
FLOORS = {EPSILON: 1.0, MU: 0.0}  # smallest passive high-frequency value
CONSISTENT, BORDERLINE, INCONSISTENT = 'consistent', 'borderline', 'inconsistent'
UNDECIDED = 'undecided'  # a mismatch that a too coarse frequency step can explain
COARSE_BEND = 0.1  # distance of a row from the line between its neighbors, relative to the values nearby
MIN_ROWS = 5

DEBYE, LORENTZ, MIXED = 'debye', 'lorentz', 'mixed'
MAX_TERMS = 6
MAX_AUTOMATIC_TERMS = 4
FIT_ROWS = 600  # rows used while searching; the final solve uses all of them
CHECK_ROWS = 2000  # evenly spread rows compared in the causality check; it uses the loss of every row
BENT_ROWS = 200  # further rows compared in long files: those farthest from the line between their neighbors


def _arrays(freq_ghz, values):
    f, z = np.asarray(freq_ghz, dtype=float), np.asarray(values, dtype=complex)
    if f.size < MIN_ROWS:
        raise ValueError(f'At least {MIN_ROWS} frequencies are needed.')
    return f, z


# --- Causality ---------------------------------------------------------------

def _percent(ratio):
    value = round(100*ratio, 4)
    return f'{value:.2g}%' if value < 99.5 else f'{value:.0f}%'


@dataclass(frozen=True)
class CausalityCheck:
    """``expected_real`` is the closest real part that the loss allows."""

    quantity: str
    freq_ghz: np.ndarray
    expected_real: np.ndarray
    mismatch: np.ndarray  # |measured - expected| / |value|
    gain_rows: int
    verdict: str
    rms: float  # of the evenly spread rows
    bend: float  # largest distance of a row from the line between its neighbors, relative to the values nearby

    @property
    def worst(self) -> tuple[float, float]:
        i = int(np.argmax(self.mismatch))
        return float(self.mismatch[i]), float(self.freq_ghz[i])

    def text(self) -> str:
        name = SYMBOLS[self.quantity]
        worst, at = self.worst
        numbers = f'{_percent(self.rms)} rms, {_percent(worst)} at {at:g} GHz'
        if self.verdict == CONSISTENT:
            lead = f'{name}: consistent with a passive, causal material ({numbers}).'
        elif self.verdict == BORDERLINE:
            lead = (f'{name}: small mismatch ({numbers}). Typical of measurement error, or of a resonance '
                    'narrower than the frequency step.')
        elif self.verdict == UNDECIDED:
            lead = (f'{name}: cannot tell ({numbers}). One row lies {_percent(self.bend)} '
                    'away from the line between its neighbors, so the frequency step may be too coarse to show a '
                    'resonance. Use a finer step, or check the rows for errors.')
        elif self.rms <= 0.05:
            lead = (f'{name}: rows near {at:g} GHz do not fit the rest ({numbers}). Check them for errors, '
                    'noise, or a resonance narrower than the frequency step.')
        else:
            lead = (f'{name}: does not fit a passive, causal material ({numbers}). Check the '
                    'reference planes, calibration, phase branch, and column order.')
        if self.gain_rows:
            lead += f' {self.gain_rows} row(s) have a positive (gain) imaginary part.'
        return lead


def _outside_nodes(f):
    """Loss samples beyond the band: fine beside it, then geometric."""
    low, x, step = [], f[0], min(f[1] - f[0], f[0]/4)
    while x - step > f[0]/2:
        x -= step
        step *= 1.3
        low.append(x)
    while x > f[0]/1000:
        x /= 1.5
        low.append(x)
    high, x, step = [], f[-1], min(f[-1] - f[-2], f[-1]/2)
    while x < 2*f[-1]:
        x += step
        step *= 1.3
        high.append(x)
    while x < 1000*f[-1]:
        x *= 1.5
        high.append(x)
    return np.array(low[::-1]), np.array(high)


def _hat_transform(f, nodes):
    """Real part at ``f`` caused by unit linear hats of loss on ``nodes``.

    Integrating by parts twice leaves t ln|t| at each change of slope, which is
    finite even where a node coincides with ``f``.
    """
    edges = np.concatenate(([0.0], nodes, [1.5*nodes[-1]]))
    below = edges[None, :] - f[:, None]
    above = edges[None, :] + f[:, None]
    with np.errstate(divide='ignore', invalid='ignore'):
        kernel = np.where(below == 0, 0.0, below*np.log(np.abs(below))) + above*np.log(above)
    slope = np.diff(kernel, axis=1)/np.diff(edges)
    return np.diff(slope, axis=1)/math.pi


def check_causality(freq_ghz, values, quantity=EPSILON) -> CausalityCheck:
    """Compare the real part with the closest one that the loss allows."""
    f, z = _arrays(freq_ghz, values)
    gain_rows = int(np.sum(z.imag > 1e-9*np.abs(z)))
    line = z[:-2] + (z[2:] - z[:-2])*((f[1:-1] - f[:-2])/(f[2:] - f[:-2]))
    nearby = np.lib.stride_tricks.sliding_window_view(np.pad(np.abs(z), 2, mode='edge'), 7).max(axis=1)
    bends = np.abs(z[1:-1] - line)/np.maximum(nearby, 1e-300)
    bend = float(bends.max())
    low, high = _outside_nodes(f)
    nodes, loss = np.concatenate((low, f, high)), -z.imag
    inside = slice(low.size, low.size + f.size)
    even = np.unique(np.linspace(0, f.size - 1, min(f.size, CHECK_ROWS)).round().astype(int))
    pick = np.union1d(even, 1 + np.argsort(-bends, kind='stable')[:BENT_ROWS]) if f.size > even.size else even
    even = np.isin(pick, even)
    f, z = f[pick], z[pick]
    fixed, outside = [], []
    for start in range(0, f.size, 128):  # keeps memory small for long files
        block = _hat_transform(f[start:start + 128], nodes)
        fixed.append(block[:, inside] @ loss)
        outside.append(np.delete(block, inside, axis=1))
    fixed = np.concatenate(fixed) + FLOORS[quantity]
    # Unknown non-negative parts: loss outside the band, the high-frequency
    # constant, and a free-carrier term from loss near zero frequency.
    unknown = np.column_stack((np.concatenate(outside), np.ones_like(f), -(f[0]/f)**2))
    weight = 1/np.maximum(np.abs(z), 1e-6)
    scaled = (unknown*weight[:, None])[even]
    size = np.linalg.norm(scaled, axis=0)
    amounts, _norm = nnls(scaled/size, ((z.real - fixed)*weight)[even], maxiter=50*size.size)
    expected = fixed + unknown @ (amounts/size)
    mismatch = np.abs(z.real - expected)*weight
    rms, worst = math.sqrt(np.mean(mismatch[even]**2)), mismatch.max()
    verdict = (INCONSISTENT if rms > 0.05 or worst > 0.15 else
               BORDERLINE if rms > 0.02 or worst > 0.06 else CONSISTENT)
    if verdict == INCONSISTENT and rms > 0.05 and bend > COARSE_BEND:
        verdict = UNDECIDED
    return CausalityCheck(quantity, f, expected, mismatch, gain_rows, verdict, rms, bend)


# --- Debye / Lorentz ---------------------------------------------------------

@dataclass(frozen=True)
class Term:
    """One relaxation (Debye) or resonance (Lorentz) in GHz."""

    kind: str
    strength: float
    frequency: float
    width: float = 0.0  # Lorentz full width γ/2π

    def response(self, f):
        return self.strength*_unit(self.kind, f, self.frequency, self.width)


def _unit(kind, f, frequency, width):
    if kind == DEBYE:
        return 1/(1 + 1j*f/frequency)
    return frequency**2/(frequency**2 - f*f + 1j*f*width)


@dataclass(frozen=True)
class DispersionFit:
    """constant + Σ terms - j·conduction/f. Passive and causal by construction."""

    quantity: str
    constant: float
    terms: tuple[Term, ...]
    conduction: float
    rms: float
    worst: float
    worst_ghz: float
    band: tuple[float, float] = field(default=(0.0, 0.0))
    loss_error: float = 0.0  # rms error of the imaginary part, relative to its own rms

    def __call__(self, freq_ghz) -> np.ndarray:
        f = np.asarray(freq_ghz, dtype=float)
        total = self.constant - 1j*self.conduction/f
        for term in self.terms:
            total = total + term.response(f)
        return total

    @property
    def conductivity(self) -> float:
        """Conductivity in S/m that gives the 1/f loss."""
        return self.conduction*2*math.pi*1e9*EPS0

    def text(self) -> str:
        name = SYMBOLS[self.quantity]
        lines = [f'{name}: fit error {_percent(self.rms)} rms, {_percent(self.worst)} at {self.worst_ghz:g} GHz; '
                 f'loss alone {_percent(self.loss_error)} rms',
                 f'  {name}∞ = {self.constant:.6g}']
        for i, term in enumerate(self.terms, 1):
            if term.kind == DEBYE:
                line = (f'  {i}. Debye: Δ{name} = {term.strength:.6g}, relaxation {term.frequency:.6g} GHz '
                        f'(τ = {1e3/(2*math.pi*term.frequency):.4g} ps)')
            else:
                line = (f'  {i}. Lorentz: Δ{name} = {term.strength:.6g}, resonance {term.frequency:.6g} GHz, '
                        f'width {term.width:.6g} GHz')
            if not self.band[0] <= term.frequency <= self.band[1]:
                line += ' — outside the data, so poorly determined'
            lines.append(line)
        if self.conduction:
            lines.append(f'  Conductivity = {self.conductivity:.4g} S/m')
        if self.loss_error > 0.2:
            lines.append('  The loss is fitted poorly. If it matters, lower the fit error target or choose more '
                         'terms.')
        return '\n'.join(lines)


class _Problem:
    """Best non-negative strengths for given term frequencies and widths."""

    def __init__(self, f, z, floor, conduction):
        self.f, self.floor = f, floor
        self.weight = 1/np.maximum(np.abs(z), 1e-6)
        shifted = (z - floor)*self.weight
        self.target = np.concatenate((shifted.real, shifted.imag))
        self.base = [self.column(np.ones_like(f, dtype=complex))]
        if conduction:
            self.base.append(self.column(-1j*f[0]/f))

    def column(self, response):
        scaled = response*self.weight
        return np.concatenate((scaled.real, scaled.imag))

    def solve(self, shapes):
        columns = self.base + [self.column(_unit(kind, self.f, *shape)) for kind, *shape in shapes]
        matrix = np.column_stack(columns)
        amounts, norm = nnls(matrix, self.target)
        return amounts, matrix @ amounts - self.target, norm


def _pack(shapes):
    out = []
    for kind, frequency, width in shapes:
        out.append(math.log(frequency))
        if kind == LORENTZ:
            out.append(math.log(width/frequency))
    return np.array(out)


def _unpack(kinds, x):
    shapes, i = [], 0
    for kind in kinds:
        frequency = math.exp(x[i])
        i += 1
        width = 0.0
        if kind == LORENTZ:
            width = frequency*math.exp(x[i])
            i += 1
        shapes.append((kind, frequency, width))
    return shapes


def _polish(problem, shapes, limits):
    kinds = [kind for kind, _f, _w in shapes]
    low, high = [], []
    for kind in kinds:
        low.append(math.log(limits[0]))
        high.append(math.log(limits[1]))
        if kind == LORENTZ:
            low.append(math.log(1e-3))
            high.append(math.log(20.0))
    start = np.clip(_pack(shapes), np.array(low) + 1e-9, np.array(high) - 1e-9)
    result = least_squares(lambda x: problem.solve(_unpack(kinds, x))[1], start, bounds=(low, high),
                           xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=200)
    return _unpack(kinds, result.x)


def _candidates(f, kind):
    found = []
    if kind in (DEBYE, MIXED):
        found += [(DEBYE, x, 0.0) for x in np.geomspace(f[0]/30, f[-1]*30, 40)]
    if kind in (LORENTZ, MIXED):
        found += [(LORENTZ, x, x*w) for x in np.geomspace(f[0]/3, f[-1]*3, 40)
                  for w in (0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0)]
    return found


def fit_dispersion(freq_ghz, values, quantity=EPSILON, *, kind=MIXED, count=None, tolerance=0.01,
                   conduction=False, check_stop=lambda: None) -> DispersionFit:
    """Fit relative error with ``count`` terms, or the fewest that reach ``tolerance``.

    Strengths, the constant and the conductivity are solved exactly as a
    non-negative linear problem inside the search over frequencies and widths.
    """
    if kind not in (DEBYE, LORENTZ, MIXED):
        raise ValueError(f'Unknown dispersion model: {kind}')
    if count is not None and not 0 <= count <= MAX_TERMS:
        raise ValueError(f'Use between 0 and {MAX_TERMS} terms.')
    if not (math.isfinite(tolerance) and tolerance > 0):
        raise ValueError('The fit error target must be > 0.')
    f, z = _arrays(freq_ghz, values)
    per_term = 2 if kind == DEBYE else 3
    most = min(MAX_TERMS, (2*f.size - 2)//per_term)
    if count is not None and count > most:
        raise ValueError(f'{f.size} frequencies support at most {most} terms.')
    pick = np.unique(np.linspace(0, f.size - 1, min(f.size, FIT_ROWS)).round().astype(int))
    search = _Problem(f[pick], z[pick], FLOORS[quantity], conduction)
    limits = (f[0]/100, f[-1]*100)

    def error(shapes):
        return search.solve(shapes)[2]/math.sqrt(pick.size)

    found = [[]]
    errors = [error([])]
    while len(found) - 1 < (min(most, MAX_AUTOMATIC_TERMS) if count is None else count):
        if count is None and errors[-1] <= tolerance:
            break
        check_stop()
        shapes = found[-1]
        ranked = sorted(((error(shapes + [new]), new) for new in _candidates(f, kind)), key=lambda x: x[0])
        starts = []
        for wanted in (DEBYE, LORENTZ):  # polish the two best of each kind
            starts += [new for _e, new in ranked if new[0] == wanted][:2]
        tried = []
        for new in starts:
            check_stop()
            polished = _polish(search, shapes + [new], limits)
            tried.append((error(polished), polished))
        # A wide Lorentz term can imitate a Debye term. Prefer the simpler one.
        limit = max(tolerance, 1.1*min(e for e, _shapes in tried))
        best = min((x for x in tried if x[0] <= limit),
                   key=lambda x: (sum(kind == LORENTZ for kind, _f, _w in x[1]), x[0]))
        found.append(best[1])
        errors.append(best[0])
    if count is None:
        # Without reaching the target, extra terms must earn their place.
        enough = max(tolerance, 1.25*min(errors))
        chosen = next(shapes for shapes, e in zip(found, errors) if e <= enough)
    else:
        chosen = found[count]

    full = _Problem(f, z, FLOORS[quantity], conduction)
    amounts, _residual, _norm = full.solve(chosen)
    first = len(full.base)
    terms = tuple(sorted((Term(shape[0], float(a), shape[1], shape[2])
                          for shape, a in zip(chosen, amounts[first:]) if a > 0), key=lambda t: t.frequency))
    fit = DispersionFit(quantity, FLOORS[quantity] + float(amounts[0]), terms,
                        float(amounts[1]*f[0]) if conduction else 0.0, 0.0, 0.0, 0.0, (float(f[0]), float(f[-1])))
    miss = np.abs(fit(f) - z)/np.maximum(np.abs(z), 1e-6)
    i = int(np.argmax(miss))
    loss = float(np.linalg.norm(z.imag))
    loss_error = float(np.linalg.norm(fit(f).imag - z.imag))/loss if loss > 0 else 0.0
    return DispersionFit(quantity, fit.constant, terms, fit.conduction, float(np.sqrt(np.mean(miss**2))),
                         float(miss[i]), float(f[i]), fit.band, loss_error)


def fitted_table(eps_fit: DispersionFit, mu_fit: DispersionFit, freq_ghz) -> MaterialTable:
    f = [float(x) for x in freq_ghz]
    return MaterialTable(f, eps_fit(f).tolist(), mu_fit(f).tolist())
