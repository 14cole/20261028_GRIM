"""Separate coefficient loss from polarization projection at very small sizes."""
from collections import OrderedDict

import numpy as np

from .dual_series import target, R, MEDIA, LAYERS
from .krylov_report import ROOT, read, field
from .radial_precision import SAMPLES, cartesian, field as conventional


def references():
    rows = read(ROOT/'radial_precision.jsonl')
    assert [(r['kind'],r['ka']) for r in rows]==SAMPLES
    assert all(r['mpmath']==rows[0]['mpmath'] and r['digits']==90 and r['degree']==14 for r in rows)
    data = OrderedDict()
    for r in rows:
        key = r['kind'],r['ka']
        x = key[1]
        a,b = field(r,'lower'),field(r,'coefficients')
        assert (a.shape,b.shape)==((2,10),(2,14))
        u,v = conventional(a,x),conventional(b,x)
        ref = cartesian(b,x)
        assert ref.shape==(168,4)
        peak = abs(ref).max()
        err = abs(u-v).max()/peak
        assert err<2.e-14 and abs(err-r['angular_change'])<1.e-14
        assert abs(ref-v).max()<4.e-14*peak
        assert abs(cartesian(a,x)-ref).max()<2.e-14*peak
        data[key] = ref
    return data


def main():
    data = references()
    raw = read(ROOT/'radial_precision.jsonl')
    text = [
        '# Accuracy of the reference near a polarization zero','',
        'Use the [bistatic directions](LONG_WAVE.md) and the same four radar channels. '
        f'The sphere has radius {R:g} m. Match the tangential traces of each '
        'spherical harmonic at all concentric interfaces. Evaluate Riccati–Bessel '
        'functions and their derivatives in extended decimal precision using '
        f"mpmath {raw[0]['mpmath']} (BSD license, only needed to regenerate the "
        'coefficients). Form the exterior outgoing coefficient as a ratio of '
        'determinants. All interfaces use the same time and loss conventions as '
        'the solver. Round only the final coefficients to complex double.','',
        '## Material controls','',
        '| label | inner boundary | outer radius m | εᵣ | μᵣ |',
        '|---|---|---:|---|---|']
    for name,(e,m) in MEDIA.items():
        text.append(f'| {name} | center | {R:g} | {e} | {m} |')
    for name,layers in LAYERS.items():
        inner = 'PEC at 0.08 m'
        for r,e,m in layers:
            text.append(f'| {name} | {inner} | {r:g} | {e} | {m} |')
            inner = f'{r:g} m'
    text += [
        '', '## Independent angular check','',
        'Let c be the cosine between incident propagation and receive direction. '
        'Let P and S be the dyads of the parallel and perpendicular unit vectors '
        'in their scattering plane. The ordinary formula sums separately in P and S. '
        'For the second calculation evaluate D = S + cP directly as the dot '
        'product of the two polarization vectors. Form M = P + cS by taking '
        'the dot product after crossing each vector with its propagation direction. '
        'With the usual Mie angular functions π and τ define '
        'u = τₙ − cπₙ = (n−1)cπₙ − (n+1)πₙ₋₁. The n-th term is proportional to','',
        '```text','πₙ (aₙ D + bₙ M) + u (aₙ P + bₙ S).','```','',
        'Here u vanishes for both dipoles. In particular a perpendicular electric '
        'receive channel can have D exactly zero. This avoids subtracting leading '
        'electric fields to obtain a small residual. Retain the phase of the '
        'translated center. At parallel or antiparallel directions take u = 0.','',
        'Compare 10 terms at 60 decimal digits to 14 at 90, and the two angular '
        'formulas at the higher setting. Then compare the original double radial '
        'series with that higher setting using Cartesian projections. Give '
        'maximum absolute complex differences divided by the corresponding '
        'peak. A flip crosses the 1e−12 relative null threshold between the old '
        'and the higher precision calculation. Count each look and channel.','',
        '| material | k₀a | orders and precision | angular | original | flips | max flipped reference / peak |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for row,(key,exact) in zip(raw,data.items(),strict=True):
        name,x = key
        prev = target(name,x)
        typical = conventional(field(row,'coefficients'),x)
        peak = abs(exact).max()
        changed = (abs(prev)>1.e-12*abs(prev).max())!=(abs(exact)>1.e-12*peak)
        lost = int(changed.sum())
        worst = f'{abs(exact[changed]).max()/peak:.6g}' if lost else '–'
        text.append(f"| {name} | {x:g} | {row['angular_change']:.3g} | "
                    f"{abs(exact-typical).max()/peak:.3g} | {abs(exact-prev).max()/peak:.4g} | "
                    f"{lost} | {worst} |")
    text += [
        '', 'The nearly transparent nonmagnetic case loses precision in the '
        'ordinary radial series. Report leakage at numerical zeros separately '
        'from dB errors. At the larger electrical size the weak returns remain '
        'above the numerical threshold. Both angular and radial checks are '
        'comparisons of expansions of the same spherical boundary problem. '
        'They cannot establish the accuracy of the arbitrary-shape solver.','',
        '## Repeat','',
        '```sh',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        f"python -m pip install mpmath=={raw[0]['mpmath']}",
        'nice -n 19 python -m checks.radial_precision >results/radial_precision.jsonl',
        'python -m checks.radial_report','```','',
        'With the [saved coefficients](radial_precision.jsonl) only the last command is needed.','']
    (ROOT/'RADIAL_PRECISION.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    main()
