"""T4. Conditional analytic envelopes, held-out coverage and alias challenge."""
import csv
import numpy as np
from probe import sector, pair
from sweep import C, OUT, CAL, NAMES, STEPS, TEST, powers, write, dense, stats, db


def chord_levels(z):
    """Continuous RMS, median, P90 and max of equal-interval I/Q chords."""
    start = z[:, :-1]
    delta = np.diff(z, axis=1)
    a = abs(delta)**2
    b = (start.conj()*delta).real
    c = abs(start)**2
    hi = (abs(z)**2).max(axis=1)
    rms = np.sqrt((a/3 + b + c).mean(axis=1))
    const = a == 0
    safe = np.where(const, 1, a)
    t0 = -b/safe
    d2 = c + b*t0

    def quantile(alpha):
        # Solve |start + t delta| <= threshold on t in [0,1].
        lower = np.zeros_like(hi)
        upper = hi
        for _ in range(48):
            power = (upper + lower)/2
            r = np.sqrt(np.maximum(0., (power[:, None]-d2)/safe))
            size = np.maximum(0., np.minimum(1., t0+r)-np.maximum(0., t0-r))
            mass = np.where(const, c <= power[:, None], size).mean(axis=1)
            below = mass < alpha
            lower = np.where(below, power, lower)
            upper = np.where(below, upper, power)
        return np.sqrt(upper)
    return np.stack([rms, quantile(.5), quantile(.9), np.sqrt(hi)], axis=1)


def interval(z, q, sum_abs, rate=np.inf):
    """Centered disk. rate = 2 D f/c for angle, +infinity for frequency."""
    curvature = sum_abs*(np.pi**2 + np.pi/rate)
    envelope = (curvature*q*q/8)
    amp = chord_levels(z)
    low = np.maximum(0., amp - envelope)
    high = amp + envelope
    return db(amp**2), db(low**2), db(high**2)


def run():
    with (OUT/'sweep.csv').open() as f:
        table = list(csv.DictReader(f))
    rows = []
    for axis in ('deg', 'MHz'):
        d, f, w = (10, 10, 8) if axis == 'deg' else (10, 1, 8)
        rate = 2*d*f*1.e9/C if axis == 'deg' else np.inf
        length = np.degrees(w/rate) if axis == 'deg' else w*C/(2*d*1.e6)
        z = powers(axis, d, f, w, length, 512, field=True)[CAL:]
        truth = dense(abs(z)**2)
        for q in STEPS:
            measured = z[:, ::int(q*512)]
            coord = np.linspace(-length/2, length/2, measured.shape[1]) if axis == 'deg' else (
                f*1.e9 + np.linspace(0., length*1.e6, measured.shape[1]))
            # Independent backend check on the first held-out cloud in each cell.
            s, delta = sector(axis, coord, measured[0])
            cases = [('cloud', measured, truth, 4.)]
            # Exact whole periods with random initial phase. Conditional
            # prediction intervals estimated for diffuse clouds should fail.
            if axis == 'MHz':
                origin = np.random.default_rng(2492).uniform(0, 1, (TEST, 1))
                pair_measurement = pair(origin + q*np.arange(measured.shape[1]))
                exact = db([1.81, 1.81, 1.81+1.8*np.cos(np.pi*.1), 3.61])
                cases.append(('pair', pair_measurement, np.tile(exact, (TEST, 1)), 1.9))
            for kind, zz, target, k in cases:
                sampled = stats(abs(zz)**2)
                estimate, lower, upper = interval(zz, q, k, rate)
                for j, name in enumerate(NAMES):
                    cell = next(r for r in table if r['axis_unit'] == axis
                                and int(r['D_m']) == d and int(r['GHz_at_center_or_start']) == f
                                and int(r['cycles']) == w and float(r['q']) == q
                                and r['stat'] == name)
                    radius = float(cell['radius95_dB'])
                    abs_err = abs(sampled[:, j]-target[:, j])
                    conf = (abs_err <= radius).sum()
                    bound = np.maximum(abs(sampled[:, j]-lower[:, j]),
                                       abs(sampled[:, j]-upper[:, j]))
                    covered = ((target[:, j] >= lower[:, j]-1.e-6)
                               & (target[:, j] <= upper[:, j]+1.e-6))
                    assert covered.all()
                    if kind == 'cloud':
                        assert conf == int(cell['covered_n'])
                    rows.append(dict(axis=axis, kind=kind, q=q, stat=name,
                                     p95_abs_dB=np.quantile(abs_err, .95),
                                     radius95_dB=radius, covered_n=conf,
                                     analytic_covered_n=covered.sum(),
                                     analytic_within_3dB_n=(bound <= 3.).sum(),
                                     analytic_within_1dB_n=(bound <= 1.).sum(),
                                     chord_p95_abs_dB=np.quantile(
                                         abs(estimate[:, j]-target[:, j]), .95),
                                     sector_math_max_dB=delta if kind == 'cloud' else ''))
    write('bounds.csv', rows)


if __name__ == '__main__':
    run()
