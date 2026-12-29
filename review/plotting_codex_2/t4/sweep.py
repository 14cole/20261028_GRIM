"""T4. Synthetic fixed-sector sweep, independent of GRIM. Run in repository root."""
import csv
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
C = 299792458.
CAL = 255
TEST = 256
N = CAL + TEST
NAMES = ('mean', 'median', 'P90', 'max')
STEPS = (0.0625, 0.125, 0.25, 0.5, 1., 2.)


def db(p):
    return 10 * np.log10(np.maximum(1.e-30, p))


def stats(p):
    """Independent sampled reference. Rows are cases, columns are looks."""
    n = p.shape[1]
    lo, hi = (n - 1) // 2, n // 2
    k = (9 * n - 1) // 10
    part = np.partition(p, (lo, hi, k), axis=1)
    return db(np.stack([p.mean(axis=1), (part[:, lo] + part[:, hi]) / 2,
                        part[:, k], p.max(axis=1)], axis=1))


def dense(p):
    """Exact CDF for line segments between dense power samples.

    Each segment contributes a uniform CDF ramp in power. Sum slope changes
    at ordered knots. Random clouds have distinct consecutive powers.
    """
    pieces = []
    for i in range(0, len(p), 32):
        r = p[i:i+32]
        n = r.shape[1] - 1
        delta = np.diff(r, axis=1)
        changes = np.diff(1/delta, axis=1, prepend=0., append=0.)
        order = np.argsort(r, axis=1)
        x = np.take_along_axis(r, order, axis=1)
        slope = np.take_along_axis(changes, order, axis=1).cumsum(axis=1)[:, :-1]
        mass = (slope * np.diff(x, axis=1)).cumsum(axis=1)
        np.testing.assert_allclose(mass[:, -1], n, rtol=1.e-6)

        def quantile(alpha):
            j = np.argmax(mass >= alpha*n, axis=1)
            ix = np.arange(len(r)), j
            return x[:, 1:][ix] - (mass[ix]-alpha*n)/slope[ix]

        pieces.append(np.stack([np.trapezoid(r, axis=1)/n, quantile(.5),
                                quantile(.9), x[:, -1]], axis=1))
    return db(np.vstack(pieces))


def geometry():
    for d in (1, 4, 10):
        for w in (2, 8, 32, 128):
            # Frequency sweeps of constant point amplitudes. Uniform initial
            # phase makes the distribution invariant to starting frequency.
            length = w * C / (2 * d * 1e6)
            if length <= 17000:
                yield 'MHz', d, 1, w, length
            for f in (1, 10, 18):
                length = np.rad2deg(w * C / (2 * d * f * 1e9))
                if length <= 180:
                    yield 'deg', d, f, w, length


def powers(unit, d, f, width, length, scale, *, field=False):
    """Dimensionless coordinates; phase at sector center absorbed into a."""
    rng = np.random.default_rng(908771)
    m = 16
    xy = rng.uniform(-.5, .5, (2, N, m))
    # Filled disk. The bounding diameter is known, not peak-to-peak estimate.
    radial = .5 * np.sqrt(xy[0] + .5)
    x = radial * np.cos(2 * np.pi * xy[1])
    y = radial * np.sin(2 * np.pi * xy[1])
    a = np.exp(2j * np.pi * rng.random((N, m))) / np.sqrt(m)
    t = np.linspace(-.5, .5, scale * width + 1)
    if unit == 'deg':
        theta = np.deg2rad(length * t)
        rate = 2 * d * f * 1e9 / C
        u, v = rate * np.sin(theta), rate * (np.cos(theta) - 1)
    else:
        u, v = np.zeros_like(t), t * width
    p = np.empty((N, t.size), dtype=complex if field else float)
    for i in range(0, N, 16):
        rows = slice(i, i + 16)
        E = np.zeros((len(x[rows]), t.size), complex)
        for j in range(m):
            delay = x[rows, j, None] * u + y[rows, j, None] * v
            E += a[rows, j, None] * np.exp(-2j * np.pi * delay)
        p[rows] = E if field else np.abs(E)**2
    return p


def calibrate(error):
    # n=255, rank=244 for a fresh exchangeable target.
    rank = int(np.ceil(.95 * (CAL + 1)))
    return np.sort(np.abs(error[:CAL]), axis=0)[rank - 1]


def run():
    rows = []
    for unit, d, f, w, length in geometry():
        scale = max(128, 4096 // w)
        p = powers(unit, d, f, w, length, scale)
        truth = dense(p)
        conv = np.abs(truth - dense(p[:, ::2]))
        print(unit, d, f, w, "max reference delta", conv.max(), flush=True)
        for q in STEPS:
            raw = p[:, ::int(q * scale)]
            error = stats(raw) - truth
            radius = calibrate(error)
            neff = (15/16) / raw[CAL:].mean(axis=1).var(ddof=1)
            for j, name in enumerate(NAMES):
                err = error[CAL:, j]
                ab = abs(err)
                rows.append(dict(axis_unit=unit, D_m=d, GHz_at_center_or_start=f,
                                 cycles=w, width=length, q=q, step=q*length/w,
                                 looks=raw.shape[1], stat=name,
                                 median_dB=np.median(err), p95_abs_dB=np.quantile(ab, .95),
                                 max_abs_dB=ab.max(), over1_n=(ab > 1).sum(),
                                 over3_n=(ab > 3).sum(), over5_n=(ab > 5).sum(),
                                 radius95_dB=radius[j], covered_n=(ab <= radius[j]).sum(),
                                 mean_Neff=neff, ref_delta_max_dB=conv[:, j].max()))
    write('sweep.csv', rows)


def write(name, rows):
    with (OUT / name).open('w', newline='') as handle:
        w = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k: f'{v:.8g}' if isinstance(v, (float, np.floating)) else v
                        for k, v in row.items()})


if __name__ == '__main__':
    run()
