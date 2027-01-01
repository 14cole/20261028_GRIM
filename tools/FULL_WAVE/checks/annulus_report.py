"""Score auxiliary-ring controls and supply a separate off-axis reference."""
from argparse import ArgumentParser
from pathlib import Path
import json

import numpy as np

from fullwave import Result

from .blind import AZ,EL,ROOT as FOLDER
from .metrics import score
from .rocket_report import read

ROOT = Path('results')
PAIR = ROOT/'annulus_selected.jsonl'


def value(row,key='field'):
    x = np.array(row[key],float).view(complex)
    assert x.shape==(len(AZ)*len(EL),4) and np.isfinite(x).all()
    return x


def comparison(a,b):
    data = score(a,b)
    return (f"{data['above_floor']} | {data['pct_1dB']:.2f}% | "
            f"{data['over_3dB']} | {data['worst_dB']:.6g} | "
            f"{data['looks']-data['above_floor']} | {data['weak_over_3dB']} | "
            f"{data['weak_worst_dB']:.6g} | {data['relative_complex_peak']:.5g}")


def candidate(a,b):
    assert a['ghz']==b['ghz'] and a['name']!=b['name']
    assert a['case']==b['case']=='meridian_trace'
    power = score(value(a),value(b))
    return dict(name='annulus',case='control',ghz=a['ghz'],tx=None,source='Müller',
                seconds=a['seconds']+b['seconds'],peak_MiB=max(a['peak_MiB'],b['peak_MiB']),
                cpu=a['cpu'],threads=1,first_s=a['seconds'],coarse=a['field'],fine=b['field'],
                levels=[a['name'],b['name']],**power)


def run(files,coarse,fine,install):
    rows = [row for path in files for row in read(path)]
    records = {r['name']:r for r in rows}
    host = rows[0]['cpu']
    assert len(rows)==len(records)
    assert all(r['cpu']==host and r['threads']==1 and r['system']=='linux' for r in rows)
    reference = records[fine]
    pair = candidate(records[coarse],reference)
    if install:
        FOLDER.mkdir(parents=True,exist_ok=True)
        data = value(reference).reshape(len(AZ),len(EL),1,4)
        record = Result(AZ,EL,np.array([pair['ghz']]),data,[],None)
        record.save(FOLDER/'annulus.grim')
        PAIR.write_text(json.dumps(pair,allow_nan=False)+'\n',encoding='utf8')
    else:
        selected, = read(PAIR)
        for k in ('coarse','fine'):
            np.testing.assert_array_equal(selected[k],pair[k])
    work,traces,scores = [],[],[]
    for row in rows:
        tag,d = row['name'],row['details']
        timing = (f"{d['terms_m'][-1]:.3g} | {row['seconds']:.3f} | "
                  f"{row['cpu_s']:.3f} | {row['peak_MiB']:.1f} |")
        if row['case']=='auxiliary_rings':
            low = d['residuals'][:3]
            work.append(f"| {tag} | {row['layers']} | {row['edge']} | {row['spacing']:g} | "
                        f"{d['m']} | {d['quadrature']} | {d['tests']} | {d['columns']} | "
                        f"{min(d['ranks'])} | {max(low):.3g} | "+timing)
        else:
            assert row['case']=='meridian_trace'
            traces.append(f"| {tag} | {row['intervals']} | {row['grade']} | {d['nodes']} | "
                          f"{d['last']} | {d['near']} | {d['angular']} | {d['tests']} | "
                          f"{d['columns']} | {max(d['residuals']):.3g} | "+timing)
        if 'target' in row:
            a,b = value(row),value(row,'target')
            assert abs(b[:,2:]).max()<1.e-14
            scores.append(f"| {tag} | series | {comparison(a[:,:2],b[:,:2])} | {row['leak']:.3g} |")
        elif tag!=fine:
            scores.append(f"| {tag} | {fine} | {comparison(value(row),value(reference))} | – |")
    lines = [
        '# An independent reference for the dielectric annulus','',
        'The meridian for this [held-out shape](BLIND.md) is an off-axis closed '
        'loop. GHOST rejected it. Preserve [that result](blind_control.jsonl) '
        'and keep the entire central hole. The independent computation models '
        'the smooth revolution of the prescribed polygonal section. The 3-D '
        'input has 80 planar sectors. The difference includes faceting.','',
        '## Auxiliary rings','',
        'In each homogeneous medium use its own outgoing Green function '
        'G = exp(−ikR)/R with the common 4π factor absorbed into the fitted amplitudes. '
        'For a point dipole p define N = pG + ∇(p·∇G)/k² and M = j∇G × p / k. '
        'If ζ is the medium impedance divided by η₀, the pairs '
        '(E, η₀H) = (N, M/ζ) and (M, −N/ζ) satisfy Maxwell’s equations away '
        'from the source. Distribute each dipole around a circle of radius a, '
        'along its azimuthal tangent p, weighted by exp(jmφ) dφ/(2π). The '
        'source derivative in p·∇G is −∂φG/a. Integration by parts replaces '
        'it by jmG/a. This removes the second spatial derivative.','',
        'Place rings inside the body to represent scattered fields and outside '
        'to represent transmitted fields. Use evenly spaced points offset from '
        'the sides and geometric sequences on each corner bisector. Enforce '
        'tangential E and H continuity by weighted least squares on the exact '
        'surface. Use Gauss points on graded subintervals, with the surface '
        'area factor. Separate all azimuthal orders. Scale each column to unit '
        'norm and use pivoted complete orthogonal factorization at a relative '
        f"cutoff of {records['ball24']['details']['rcond']:.2g}. No surface mesh or "
        'production field kernel enters this fit.','',
        'With both field and source off the axis let h be their meridian '
        'separation divided by the geometric mean radius. Use reflection about '
        'the observation meridian to integrate the circle on [0, π], via '
        'φ = h sinh(t asinh(π/h)), 0 ≤ t ≤ 1. This resolves the scale of a '
        'nearby ring. For incident and radiated plane waves use the Bessel '
        'expansion of exp(jkρ sin θ cos φ). Use evenness of the co-polar '
        'amplitudes to sum negative orders. Reflection makes the two meridian '
        'cross fields zero. Rotate both polarization bases back and restore '
        'the two-way translation phase for the prescribed receiver array.','',
        '## Independent Müller trace equation','',
        'A small last harmonic does not test errors in satisfying the interface '
        'conditions at lower orders. Use a second formulation with unknowns '
        'J = n × h and M = −n × E on the actual boundary, where h = η₀ H. '
        'Let R denote a left quarter turn in meridian and azimuth coordinates. '
        'For medium d let S_d be the vector single layer with kernel '
        'exp(−ik_d R₁₂)/(4π R₁₂) and K_d the tangential principal value of '
        'curl S_d. Let T_d = j k₀ μ_d (I + ∇∇·/k_d²) S_d. Use the same '
        'magnetic expression with μ_d replaced by ε_d. Subscripts 0 and i '
        'indicate air and the ring. The difference T = T₀ − εᵢ Tᵢ equals '
        'the corresponding magnetic difference weighted by μᵢ.','',
        '~~~text',
        '[ T                                    K₀ − εᵢ Kᵢ + (1+εᵢ) R/2 ] [ J ]   [ Einc,t ]',
        '[ −K₀ + μᵢ Kᵢ − (1+μᵢ) R/2             T                     ] [ M ] = [ hinc,t ]',
        '~~~','',
        'Cancel the leading 1/R₁₂³ terms analytically in the difference. '
        'Evaluate the small-argument difference by series and use stable '
        'half-angle factors in each curl. Discretize both tangential components '
        'by polynomial interpolation through Gauss points on graded meridian '
        'intervals. Split each self interval around the observation node, '
        'mapping each half by a cubic substitution. Map adjacent intervals '
        'quadratically toward the shared end. Integrate around each circle on '
        'a stretched near arc and a regular outer arc. The two controls '
        'share incident coefficients and frame transformations. They have '
        'separate interactions, unknowns, linear solves and radiation integrals. '
        'See [the dipole method](../checks/ring_sources.py) and '
        '[the trace method](../checks/meridian_trace.py).','',
        '## Checks','',
        'First test spherical meridians of radius 0.052 m with the same material '
        'at 1.445 GHz. Compare to the exact transmission series in the same '
        'frame. Report co-polar dB errors and absolute cross leakage for this '
        'control. For the annulus include all four channels. Results through '
        '−40 dB and weaker samples are shown separately, relative to the joint '
        'peak. ΔF measures the largest complex change divided by that peak. '
        'Changing the number and locations of the auxiliary sources checks '
        'sensitivity. It does not establish the absolute error on the annulus.','',
        '| test | reference | band | ≤1 dB | >3 | worst dB | weak | >3 | weak dB | ΔF | cross m |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*scores,'',
        f'Linux x64, {host}, one low-priority CPU worker per run on a shared '
        'four-core quota. Fresh process per case. Peak RSS in MiB. Depth is '
        'the number of samples per bisector or per sphere meridian. Side gives '
        'extra sources along each flat face. Step is the natural log distance '
        'ratio. Show last order, angular quadrature count, meridian test sites, '
        'system columns and minimum numerical rank. Fit gives the largest '
        'relative residual of the weighted boundary equations among the first '
        'three modes, including all directions and polarizations. Last m is the '
        'largest absolute far field in meters from the last retained order.','',
        '| test | depth | side | step | order | quad | sites | cols | rank | fit | last m | '
        'wall s | CPU s | MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
        *work,'',
        'For the Müller method give intervals per line or sphere meridian, '
        'grading exponent, nodes per interval, last order, quadrature order on '
        'each close subinterval and each azimuthal arc, test sites, system '
        'columns and worst relative linear residual. The linear residual here '
        'measures a square system at its collocation points. The least squares '
        'fit above also measures representational error.','',
        '| test | intervals | grade | nodes | order | near | arc | sites | cols | '
        'residual | last m | wall s | CPU s | MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
        *traces,'',
        f'The [two controls](annulus_selected.jsonl) are {coarse} and {fine}. '
        'Generate the fine grid file before the separate 3-D test.','',
        '## Reproduce from tools/FULL_WAVE','','```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for path in files:
        source = read(path)
        tags = ' '.join(row['name'] for row in source)
        program = 'annulus_control' if source[0]['case']=='auxiliary_rings' else 'trace_control'
        lines += [f'for case in {tags}; do',
                  f'  nice -n 19 python -m checks.{program} "$case" || exit',
                  f'done >{path.as_posix()}']
    lines += [f'python -m checks.annulus_report --install --coarse {coarse} --fine {fine} '+
              ' '.join(p.as_posix() for p in files),'```','']
    (ROOT/'ANNULUS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+',type=Path)
    p.add_argument('--coarse',required=True)
    p.add_argument('--fine',required=True)
    p.add_argument('--install',action='store_true')
    run(**vars(p.parse_args()))
