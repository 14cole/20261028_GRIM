"""Resolve nonsymmetric material targets without triangulation. Retain complex controls."""
from argparse import ArgumentParser
from pathlib import Path
import json

import numpy as np

from .audit import require
from .repeated import package,field
from .star_cases import AZ,EL,CASES
from .volume_series_report import error


ROOT = Path('results')
STORAGE = ROOT/'star_reference.npz'
ORDERS = (16,20)


def controls(collect):
    rows = {}
    values = {}
    for degree in ORDERS:
        source = ROOT/f'star_series{degree}.jsonl'
        lines = [json.loads(s) for s in source.read_text(encoding='utf8').splitlines()]
        require([x['label'] for x in lines]==list(CASES),'Expected all selected geometries')
        for r in lines:
            name = r['label']
            require(r['degree']==degree and r['ghz']==CASES[name][2],'Control settings changed')
            rows[degree,name] = r
            if collect:
                with np.load(Path('scratch')/f'star-{name}-{degree}.npz') as v:
                    np.testing.assert_array_equal(v['az'],AZ)
                    np.testing.assert_array_equal(v['el'],EL)
                    for n,key in ((degree-4,'coarse'),(degree,'field')):
                        value = v[key]
                        tag = f'{name}-{n}'
                        if tag in values:
                            np.testing.assert_allclose(values[tag],value,atol=2.e-13,rtol=2.e-12)
                        values[tag] = value
    if collect:
        package(STORAGE,values)
    return rows


def get(data,name,degree=20):
    current = field(data,f'{name}-{degree}')
    require(current.shape==(len(AZ)*len(EL),4) and np.isfinite(current).all(),'Bad star control')
    return current


def score(x,y):
    return error(x[:,None,:],y[:,None,:])


def review(collect):
    rows = controls(collect)
    cpu, = {r['cpu'] for r in rows.values()}
    require(all(r['threads']==1 and r['system']=='linux' for r in rows.values()),'Platform changed')
    costs = []
    geometry = []
    with np.load(STORAGE) as archive:
        for (degree,name),r in rows.items():
            t = score(get(archive,name,degree-4),get(archive,name,degree))
            for k,v in r['error'].items():
                np.testing.assert_allclose(t[k],v,atol=1.e-8,rtol=1.e-9)
            s = r['fine']
            costs.append(f"| {name} | {degree-4}→{degree} | {s['rows']:,} × {s['cols']:,} | "
                         f"{r['seconds']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | "
                         f"{s['max_trace']:.5g} | {s['rms_trace']:.5g} | {t['band']:.5g} | "
                         f"{t['dark']:.5g} | {t['peak']:.5g} |")
            print(costs[-1])
    for name,(obj,z,ghz) in CASES.items():
        prop = 'PEC' if z==0. else (f'ε = {z[0]}, μ = {z[1]}' if isinstance(z,tuple) else f'{z} Ω')
        geometry.append(f'| {name} | {ghz:g} | {obj.axes} | {obj.terms or "–"} | {prop} |')
    lines = [
        '# Maxwell controls on smooth three-dimensional surfaces','',
        'Fit the two tangential electric and magnetic traces on the actual analytic',
        'boundary. The unknowns are expansion coefficients. This reference uses',
        'no CAD triangles, edge currents, operator assembly or solves from FULL_WAVE.',
        'Check residuals on a second grid, and fields across expansion orders.',
        '',
        '## Targets','',
        'Let d be a unit vector and u its coordinates in the rotated local axes.',
        'The local radius is the reference length times',
        '',
        '~~~text',
        '1 / sqrt(Σ (uᵢ / aᵢ)²) + Σ c u₁^p u₂^q u₃^s.',
        '~~~','',
        'Each entry in the polynomial column is (c, (p, q, s)).',
        '[The fixed cases](../checks/star_cases.py) specify translations, rotations,',
        'views and lengths. Angles use the radar convention. Channels are VV, HH, VH, HV.',
        '',
        '| Target | GHz | Relative axes | Polynomial | Boundary or filling |',
        '|---|---:|---|---|---|',*geometry,'',
        '## Independent expansion','',
        'Use real spatial coordinates, complex scalar harmonics Y of degree ℓ',
        'and order m, b = ∇ΩY / √[ℓ(ℓ+1)] and t = r̂ × b.',
        'For radius ρ in local wavenumber units set',
        '',
        '~~~text',
        'M = fℓ(ρ) t',
        'D = [(ρ fℓ)′ / ρ] b + √[ℓ(ℓ+1)] fℓ Y r̂ / ρ.',
        '~~~','',
        'D is minus the normalized curl of M. With exp(+jωt), choose f = h⁽²⁾',
        'outside and f = jℓ inside. The two paired fields (E,η₀H) are',
        '(M,−j n D/μ) and (D,−j n M/μ), with n the complex refractive index.',
        'Match both tangential components of both total fields on transmission',
        'interfaces. For metal require Eₜ − Z n̂ × H = 0 with outward normal n̂.',
        'At each direction, phase both incident and received waves about the',
        'given center. The far limits of r exp(jkr) times M and D are',
        'j^(ℓ+1) t / k and j^ℓ b / k in air.',
        '',
        'Integrate by Gauss quadrature in cos θ and uniform azimuth using the',
        'analytic radial Jacobian. For degree L use L+3 polar nodes and twice',
        'as many azimuths. Scale rows by the square root of area and normalize',
        'columns. Solve for all incident polarizations by pivoted QR. Test the',
        'unweighted tangential equations on a rotated grid with one extra polar',
        'node. The series need not converge for a larger deformation or a nonsmooth',
        'object. Treat both diagnostics and order changes as evidence, never a bound.',
        '',
        '## Measured convergence','',
        f'{cpu}, Linux x64, one thread at low priority on a shared four-core quota.',
        'Wall and CPU seconds cover both orders, held-out traces, far fields and',
        'field export. Peak is process RSS. Rows, columns and residuals are for',
        'the higher order. Max trace is the largest component in incident field',
        'units. RMS is the ratio of Frobenius norms of the residual and excitation.',
        'Main and weak give worst dB changes through −40 dB and below, down to',
        '1e−12 of the peak field across all channels in each higher-order result.',
        'Complex is the maximum field change divided by that peak.',
        '',
        '| Case | Order | Rows × unknowns | Wall s | CPU s | MiB | Max trace | RMS | Main dB | Weak dB | Complex |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*costs,'',
        '## Reproduce','',
        'See [lower](star_series16.jsonl), [higher](star_series20.jsonl) and',
        '[actual complex controls](star_reference.npz). To rescore without new',
        'solves, use `python -m checks.star_reference`. Run the following',
        'from tools/FULL_WAVE to generate the controls from scratch.',
        '',
        '~~~bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'python -m unittest checks.test_star_series',
        'for degree in 16 20; do',
        '  (',
        '    for name in '+' '.join(CASES)+'; do',
        '      nice -n 19 python -m checks.star_cases "$name" --degree "$degree" || exit',
        '    done',
        '  ) >"results/star_series${degree}.jsonl" || exit',
        'done',
        'python -m checks.star_reference --collect',
        '~~~','',
    ]
    (ROOT/'STAR_REFERENCE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    review(**vars(p.parse_args()))
