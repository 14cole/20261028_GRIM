"""Extract ε and μ of a flat sample from measured two-port S-parameters.

The sample fills a TEM line (free space or coax) or a rectangular guide in its
TE10 mode, given by the cutoff frequency. Values follow e^(+jωt), the
convention of Touchstone files and of FREDDY: S21 phase falls with frequency
and loss is a negative imaginary part.

Two methods are available. The Nicolson-Ross-Weir (NRW) equations give ε and μ
exactly, but lose accuracy for low-loss samples near a half wave, where S11
vanishes. Assuming μ = 1 avoids that by fitting ε to S11 and S21 together.

This module is Qt-free.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import re

import numpy as np

from .compute import C0, MaterialTable
from .table_conversion import TableOptions, number, suggest_column, table_rows

FREQUENCY_TO_GHZ = {'hz': 1e-9, 'khz': 1e-6, 'mhz': 1e-3, 'ghz': 1.0, 'thz': 1e3}
MAX_BRANCH = 200
NOT_MEASURED = 1e-6  # -120 dB, below any network analyzer
UNEVEN = 0.05  # largest |difference| expected between the two directions
RISING = ('The phase through the sample rises with frequency. Near a strong magnetic or dielectric resonance that is '
          'correct. Otherwise the file uses the other time convention (change the e^(−iωt) option), the frequency step is '
          'too coarse, or the thickness or distances are wrong. Compare ε and μ with rough expected values before using them.')
CSV_HELP = ('An S-parameter CSV needs a frequency column with its unit (such as frequency_ghz) and '
            'S11 and S21 as s11_real, s11_imag, or s11_db, s11_deg, or s11_mag, s11_deg. '
            'S12 and S22 are optional. File Converter can rename columns.')


@dataclass(frozen=True)
class SParameters:
    freq_ghz: np.ndarray
    s11: np.ndarray
    s21: np.ndarray
    s12: np.ndarray | None = None
    s22: np.ndarray | None = None


# --- Files -------------------------------------------------------------------

def read_s_parameters(path) -> SParameters:
    """Read a two-port Touchstone file, or a CSV with named columns."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in ('.s2p', '.ts'):
        rows = _touchstone(path)
    elif re.fullmatch(r'\.s\d+p', suffix):
        raise ValueError(f'{path.name}: only two-port (.s2p) files are supported.')
    else:
        rows = _csv(path)
    f = np.array(rows['f'], dtype=float)
    if f.size == 0:
        raise ValueError(f'{path.name}: no S-parameter rows were found.')
    order = np.argsort(f, kind='stable')
    f = f[order]
    if not np.all(np.isfinite(f)) or f[0] <= 0 or np.any(np.diff(f) <= 0):
        raise ValueError(f'{path.name}: frequencies must be positive and unique.')
    values = {}
    for name in ('s11', 's21', 's12', 's22'):
        if name in rows:
            values[name] = np.array(rows[name], dtype=complex)[order]
            if not np.all(np.isfinite(values[name])):
                raise ValueError(f'{path.name}: {name.upper()} contains a non-finite value.')
    return SParameters(f, **values)


def _pair(form, a, b):
    if form == 'RI':
        return complex(a, b)
    size = 10**(a/20) if form == 'DB' else a
    return size*complex(math.cos(math.radians(b)), math.sin(math.radians(b)))


def _touchstone(path):
    scale, form, order, seen = 1.0, 'MA', ('s11', 's21', 's12', 's22'), False
    version_2 = False  # only version 2 files have [keywords]
    declared = noise = None  # (line, number of frequencies); line where version 1 noise data begin
    rows = {name: [] for name in ('f', *order)}
    with open(path, encoding='utf-8-sig', errors='replace') as stream:
        for line_no, line in enumerate(stream, 1):
            text = line.split('!', 1)[0].strip()
            if not text:
                continue
            where = f'{path.name}: line {line_no}'
            if text.startswith('['):
                version_2 = True
                key, _, value = text[1:].partition(']')
                key, value = key.strip().lower(), value.strip().lower()
                if key == 'number of ports' and value != '2':
                    raise ValueError(f'{where}: only two-port data are supported.')
                if key == 'matrix format' and value != 'full':
                    raise ValueError(f'{where}: only full matrices are supported.')
                if key == 'number of frequencies':
                    if not value.isdecimal():
                        raise ValueError(f'{where}: the number of frequencies must be a whole number.')
                    declared = line_no, int(value)
                if key == 'two-port data order' and value == '12_21':
                    order = ('s11', 's12', 's21', 's22')
                if key in ('noise data', 'end'):
                    break
                continue
            if text.startswith('#'):
                if seen:
                    continue  # only the first option line counts
                seen = True
                words = text[1:].lower().split()
                if 'r' in words:
                    del words[words.index('r'):words.index('r') + 2]
                for word in words:
                    if word in FREQUENCY_TO_GHZ:
                        scale = FREQUENCY_TO_GHZ[word]
                    elif word in ('ri', 'ma', 'db'):
                        form = word.upper()
                    elif word != 's':
                        raise ValueError(f'{where}: {word.upper()} data are not S-parameters.')
                continue
            words = text.split()
            if noise:
                if len(words) == 9:  # S-parameters go on, so that row was a damaged one
                    raise ValueError(f'{path.name}: line {noise}: expected 9 numbers for two ports, found 5.')
                continue
            try:
                numbers = [float(word) for word in words]
            except ValueError:
                raise ValueError(f'{where} contains a non-numeric value.') from None
            if len(numbers) == 5 and not version_2 and rows['f'] and numbers[0]*scale <= rows['f'][-1]:
                noise = line_no  # noise parameters follow the S-parameters
                continue
            if len(numbers) != 9:
                raise ValueError(f'{where}: expected 9 numbers for two ports, found {len(numbers)}.')
            rows['f'].append(numbers[0]*scale)
            for i, name in enumerate(order):
                rows[name].append(_pair(form, numbers[1 + 2*i], numbers[2 + 2*i]))
    if declared and declared[1] != len(rows['f']):
        raise ValueError(f'{path.name}: line {declared[0]} names {declared[1]} frequencies, '
                         f"but the file holds {len(rows['f'])}.")
    return rows


def _csv(path):
    records = table_rows(path, TableOptions(header='Yes'))
    try:
        _, names = next(records)
        columns, scale, frequency = {}, None, None
        for i, label in enumerate(names):
            base, unit = suggest_column(label)
            if base.strip().lower() in ('frequency', 'freq', 'f') and unit.lower() in FREQUENCY_TO_GHZ:
                frequency, scale = i, FREQUENCY_TO_GHZ[unit.lower()]
            columns[re.sub(r'[^a-z0-9]+', '_', label.strip().lower()).strip('_')] = i
        layout = {}
        for name in ('s11', 's21', 's12', 's22'):
            for form, a, b in (('RI', 'real', 'imag'), ('DB', 'db', 'deg'), ('MA', 'mag', 'deg')):
                if f'{name}_{a}' in columns and f'{name}_{b}' in columns:
                    layout[name] = (form, columns[f'{name}_{a}'], columns[f'{name}_{b}'])
                    break
        if frequency is None or 's11' not in layout or 's21' not in layout:
            raise ValueError(f'{path.name}: {CSV_HELP}')
        rows = {name: [] for name in ('f', *layout)}
        for line_no, row in records:
            try:
                rows['f'].append(number(row[frequency])*scale)
                for name, (form, a, b) in layout.items():
                    rows[name].append(_pair(form, number(row[a]), number(row[b])))
            except ValueError:
                raise ValueError(f'{path.name}: line {line_no} contains a non-numeric value.') from None
        return rows
    finally:
        records.close()


# --- Extraction --------------------------------------------------------------

@dataclass(frozen=True)
class SampleSetup:
    """Sample and fixture. ``gap1`` and ``gap2`` are empty lengths beside the sample."""

    thickness_m: float
    gap1_m: float = 0.0
    gap2_m: float = 0.0
    cutoff_ghz: float = 0.0  # 0 for free space or coax
    nonmagnetic: bool = False
    branch: int | None = None  # whole turns added to the unwrapped phase
    conjugate: bool = False  # the file uses e^(-iωt)
    average: bool = True  # use S22 and S12 when present
    s_error: float = 0.01  # size of the assumed S11 and S21 errors

    def __post_init__(self):
        if not (math.isfinite(self.thickness_m) and self.thickness_m > 0):
            raise ValueError('Sample thickness must be > 0.')
        for value, label in ((self.gap1_m, 'Port 1 distance'), (self.gap2_m, 'Port 2 distance'),
                             (self.cutoff_ghz, 'Cutoff frequency'), (self.s_error, 'S-parameter error')):
            if not (math.isfinite(value) and value >= 0):
                raise ValueError(f'{label} must be >= 0.')
        if self.branch is not None and not 0 <= self.branch <= MAX_BRANCH:
            raise ValueError(f'Phase branch must be between 0 and {MAX_BRANCH}.')


@dataclass(frozen=True)
class Extraction:
    freq_ghz: np.ndarray
    eps: np.ndarray
    mu: np.ndarray
    eps_error: np.ndarray  # absolute, from s_error in S11 and S21
    mu_error: np.ndarray
    branch: int
    notes: tuple[str, ...]

    @property
    def relative_error(self) -> np.ndarray:
        """Larger of the two estimated errors, relative to its value."""
        return np.maximum(self.eps_error/np.abs(self.eps), self.mu_error/np.abs(self.mu))

    def table(self, max_error: float | None = None) -> tuple[MaterialTable, str]:
        """Rows for a material CSV. Noise that looks like gain is set to zero loss."""
        keep = np.ones(self.freq_ghz.size, bool) if max_error is None else self.relative_error <= max_error
        if not keep.any():
            raise ValueError('Every frequency is above the error limit.')
        note = f'{int(keep.sum())} of {keep.size} rows kept.'
        columns = []
        for name, values in (('ε', self.eps[keep]), ('μ', self.mu[keep])):
            gain = values.imag > 0
            if gain.any():
                note += (f' {int(gain.sum())} {name} row(s) showed gain, up to '
                         f'{values.imag.max():.3g}; their loss is set to 0.')
            columns.append((values.real - 1j*np.maximum(-values.imag, 0.0)).tolist())
        return MaterialTable(self.freq_ghz[keep].tolist(), *columns), note


def _interface_and_transmission(s11, s21):
    """Reflection at the first face and one-pass transmission of the sample."""
    # Rationalized root of S11 G^2 - (1 + S11^2 - S21^2) G + S11 = 0 with |G| <= 1.
    b = 1 + s11*s11 - s21*s21
    root = np.sqrt(b*b - 4*s11*s11)
    big = np.where(np.abs(b + root) >= np.abs(b - root), b + root, b - root)
    gamma = 2*s11/big
    total = s11 + s21
    return gamma, (total - gamma)/(1 - total*gamma)


def _wavenumbers(f, cutoff):
    k0 = 2*math.pi*f*1e9/C0
    kc = 2*math.pi*cutoff*1e9/C0
    return k0, kc, np.sqrt(k0*k0 - kc*kc)


def sample_response(freq_ghz, eps, mu, thickness_m, cutoff_ghz=0.0):
    """S11 and S21 of the sample alone."""
    k0, kc, beta0 = _wavenumbers(np.asarray(freq_ghz, dtype=float), cutoff_ghz)
    gamma = np.sqrt(kc*kc - eps*mu*k0*k0 + 0j)
    gamma = np.where((gamma.real < 0) | ((gamma.real == 0) & (gamma.imag < 0)), -gamma, gamma)
    z = mu*1j*beta0/gamma
    g, t = (z - 1)/(z + 1), np.exp(-gamma*thickness_m)
    return g*(1 - t*t)/(1 - g*g*t*t), t*(1 - g*g)/(1 - g*g*t*t)


def extract(data: SParameters, setup: SampleSetup) -> Extraction:
    f = np.asarray(data.freq_ghz, dtype=float)
    if setup.cutoff_ghz >= f[0]:
        raise ValueError(f'The waveguide cutoff ({setup.cutoff_ghz:g} GHz) must be below the first '
                         f'frequency ({f[0]:g} GHz).')
    k0, kc, beta0 = _wavenumbers(f, setup.cutoff_ghz)
    notes = []
    s = {name: getattr(data, name) for name in ('s11', 's21', 's12', 's22')}
    if setup.average:
        empty = [name for name in ('s12', 's22') if s[name] is not None and np.max(np.abs(s[name])) <= NOT_MEASURED]
        if empty:
            holds, was = ('holds', 'was') if len(empty) == 1 else ('hold', 'were')
            notes.append(f'{" and ".join(name.upper() for name in empty)} {holds} only zeros (below −120 dB), as in a '
                         f'one-way measurement, and {was} left out of the average.')
            s.update(dict.fromkeys(empty))
        if s['s12'] is not None:
            uneven = float(np.max(np.abs(s['s12'] - s['s21'])))
            if uneven > UNEVEN:
                notes.append(f'S12 and S21 differ by up to {uneven:.2g}. A passive sample without magnetic bias gives '
                             'equal values: check the calibration, or clear “Average both directions” to use S21 only.')
    if setup.conjugate:
        s = {name: None if value is None else np.conj(value) for name, value in s.items()}
    # Remove the empty lengths between the reference planes and the sample.
    s11 = s['s11']*np.exp(2j*beta0*setup.gap1_m)
    s21 = s['s21']*np.exp(1j*beta0*(setup.gap1_m + setup.gap2_m))
    if setup.average and s['s22'] is not None:
        s22 = s['s22']*np.exp(2j*beta0*setup.gap2_m)
        uneven = float(np.max(np.abs(s22 - s11)))
        if uneven > UNEVEN:
            notes.append(f'S11 and S22 differ by up to {uneven:.2g} after moving the reference planes. A flat, '
                         'uniform sample gives equal values: check the two distances and the sample.')
        s11 = (s11 + s22)/2
    if setup.average and s['s12'] is not None:
        s21 = (s21 + s['s12']*np.exp(1j*beta0*(setup.gap1_m + setup.gap2_m)))/2
    if np.any(s21 == 0):
        raise ValueError('S21 is zero at some frequencies, so the sample cannot be measured there.')
    power = float(np.max(np.abs(s11)**2 + np.abs(s21)**2))
    if power > 1.02:
        notes.append(f'|S11|² + |S21|² reaches {power:.3g}. A passive sample cannot exceed 1: check the calibration.')

    d = setup.thickness_m
    _gamma, through = _interface_and_transmission(s11, s21)
    phase = np.unwrap(np.angle(through))
    steps = np.abs(np.diff(phase))
    if steps.size and np.median(np.diff(phase)) > 0:
        notes.append(RISING)
    if steps.size and steps.max() > 2.0:
        notes.append(f'The phase changes by up to {math.degrees(steps.max()):.0f}° between rows. Above 180° the '
                     'result is wrong: use a finer frequency step.')

    def solve(s11, s21, branch, nonmagnetic):
        g, t = _interface_and_transmission(s11, s21)
        angle = np.angle(t)
        angle += 2*math.pi*np.round((phase - 2*math.pi*branch - angle)/(2*math.pi))
        propagation = (-np.log(np.abs(t)) - 1j*angle)/d
        product = (kc*kc - propagation**2)/(k0*k0)
        if nonmagnetic:
            return _fit_nonmagnetic(f, product, s11, s21, d, setup.cutoff_ghz)
        mu = (1 + g)/(1 - g)*propagation/(1j*beta0)
        return product/mu, mu

    def solve_with_spread(branch, nonmagnetic):
        with np.errstate(all='ignore'):
            eps, mu = solve(s11, s21, branch, nonmagnetic)
            spread_eps = spread_mu = 0.0
            for change in (setup.s_error, 1j*setup.s_error):
                for a, b in ((change, 0), (0, change)):
                    e, m = solve(s11 + a, s21 + b, branch, nonmagnetic)
                    spread_eps = spread_eps + np.abs(e - eps)**2
                    spread_mu = spread_mu + np.abs(m - mu)**2
        return eps, mu, *(np.nan_to_num(np.sqrt(x), nan=np.inf) for x in (spread_eps, spread_mu))

    def strange(branch):
        """Large for a branch with rows that show gain, small for one with μ within 0.3 of 1.

        A wrong branch often gives gain. It gives μ = 1 across the sweep only by
        chance, while most samples have it. Neither may decide alone, because a
        small error in the thickness or the reference planes changes both.
        """
        eps, mu, spread_eps, spread_mu = solve_with_spread(branch, False)
        with np.errstate(all='ignore'):
            gain = (eps.imag > 3*spread_eps + 0.01*np.abs(eps)) | (mu.imag > 3*spread_mu + 0.01*np.abs(mu))
            magnetic = np.nan_to_num(np.minimum(np.abs(mu - 1)/0.3, 1.0), nan=1.0)
        return float((1 + 10*np.mean(gain))*(0.1 + 0.9*np.mean(magnetic)))

    branch, note = _choose_branch(f, phase, -np.log(np.abs(through))/d, kc, d, setup.branch, strange)
    if note:
        notes.append(note)
    eps, mu, spread_eps, spread_mu = solve_with_spread(branch, setup.nonmagnetic)
    if not (np.all(np.isfinite(eps)) and np.all(np.isfinite(mu))):
        raise ValueError('The extraction is singular at some frequencies. Check the thickness and reference planes.')
    if setup.nonmagnetic:
        a, b = sample_response(f, eps, mu, d, setup.cutoff_ghz)
        miss = np.sqrt((np.abs(a - s11)**2 + np.abs(b - s21)**2)/2)
        i = int(np.argmax(miss))
        if miss[i] > max(0.03, 3*setup.s_error):
            notes.append(f'With μ = 1 the S-parameters are missed by up to {miss[i]:.2g} (at {f[i]:g} GHz). The sample '
                         'may be magnetic, or its thickness or position may be wrong.')
    result = Extraction(f, eps, mu, spread_eps, spread_mu, branch, ())
    gain = (eps.imag > 1e-6*np.abs(eps)) | (mu.imag > 1e-6*np.abs(mu))
    if gain.any():
        clear = (eps.imag > spread_eps) | (mu.imag > spread_mu)
        rows = f'{int(gain.sum())} of {f.size} rows show gain (a positive imaginary ε or μ)'
        # Noise scatters around zero; gain across the sweep is no noise, however uncertain each row is.
        steady = max(float(np.median(x.imag/np.abs(x))) for x in (eps, mu)) > 0.5
        if steady or np.any(gain & clear):
            notes.append(f'{rows}, which a passive sample cannot have. '
                         'The phase branch, thickness, distances or time convention is probably wrong.')
        else:
            notes.append(f'{rows}, within the assumed S-parameter error. Noise in a low-loss sample does this, and '
                         'saving sets that loss to 0. In a thick or resonant sample, also try another phase branch.')
    weak = result.relative_error > 0.1
    if weak.any():
        notes.append(f'{int(weak.sum())} of {f.size} rows change by more than 10% for an S-parameter error of '
                     f'{setup.s_error:g}. This happens where little signal passes through'
                     + ('.' if setup.nonmagnetic else
                        ', in a very thin sample, or near a half wave in a low-loss sample. '
                        'If the sample is nonmagnetic, select μ = 1.'))
    return replace(result, notes=tuple(notes))


def _choose_branch(f, phase, loss, kc, d, wanted, strange):
    """Pick the whole turns for which phase delay and group delay agree.

    ``loss`` is the attenuation per meter, which below the sample's own cutoff
    is the main part of the propagation constant. The delays tell little near a
    resonance or in a very lossy sample, so ``strange(branch)``, which judges ε
    and μ of a branch, multiplies their disagreement.
    """
    # Noise can turn the small phase of a thin or cut-off sample slightly positive.
    least = max(0, math.ceil(np.median(phase)/(2*math.pi) - 0.05))
    if wanted is not None:
        return wanted, ''
    if f.size < 3:
        return least, 'Too few rows to choose the phase branch. Enter it if the sample is over a half wave thick.'
    apart = max(1, f.size//16)  # from row to row the phase changes mostly by noise
    errors = []
    for m in range(least, MAX_BRANCH + 1):
        beta = (2*math.pi*m - phase)/d
        # With slowly varying ε and μ: dγ/df = (γ - kc²/γ)/f for γ = loss + jβ.
        expected = d*beta*(1 + kc*kc/(beta*beta + loss*loss))/f
        turned = np.concatenate([[0.0], np.cumsum((expected[1:] + expected[:-1])/2*np.diff(f))])
        rest = d*beta - turned
        errors.append(float(np.median(np.abs(rest[apart:] - rest[:-apart]))))
        if len(errors) > 2 and errors[-1] > errors[-2] > errors[-3]:
            break
    errors = [error*strange(least + number) for number, error in enumerate(errors)]
    ranked = np.argsort(errors)
    best = least + int(ranked[0])
    note = ''
    if len(errors) > 1 and errors[ranked[0]] > 0.5*errors[ranked[1]]:
        note = (f'Phase branch {best} is uncertain; branch {least + int(ranked[1])} fits almost as well. '
                'Compare the result with a rough expected ε, or measure a thinner sample.')
    return best, note


def _fit_nonmagnetic(f, start, s11, s21, d, cutoff):
    """Least-squares ε for μ = 1 at each frequency (Gauss-Newton)."""
    one = np.ones_like(start)

    def miss(eps):
        a, b = sample_response(f, eps, one, d, cutoff)
        return a - s11, b - s21

    def cost(r):
        return np.abs(r[0])**2 + np.abs(r[1])**2

    eps = start.copy()
    residual = miss(eps)
    for _ in range(50):
        h = 1e-6*np.abs(eps)
        ahead = miss(eps + h)
        ja, jb = (ahead[0] - residual[0])/h, (ahead[1] - residual[1])/h
        step = -(np.conj(ja)*residual[0] + np.conj(jb)*residual[1])/np.maximum(np.abs(ja)**2 + np.abs(jb)**2, 1e-300)
        size = np.ones(eps.shape)
        for _halving in range(8):
            trial = miss(eps + size*step)
            worse = ~(cost(trial) <= cost(residual))
            if not worse.any():
                break
            size = np.where(worse, size/2, size)
        size = np.where(worse, 0.0, size)
        moved = size*step
        eps = eps + moved
        residual = miss(eps)
        if np.all(np.abs(moved) <= 1e-10*np.abs(eps)):
            break
    return eps, one
