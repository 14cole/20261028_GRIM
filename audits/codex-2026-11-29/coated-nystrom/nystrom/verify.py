"""Compare direct trace Nyström solutions on faceted circles and literal polygon files."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

from coated import C0, solve

cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("study", type=Path, help="Directory with fixtures, analytic, and reference subdirectories")
cli.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
args = cli.parse_args()
sys.path.insert(0, str((args.study / "analytic").resolve()))
from coated_reference import bare_fields

base = args.study
out = args.output
out.mkdir(exist_ok=True, parents=True)
arrays = {}
rows = []

def error(actual, expected):
    return float(np.max(abs(actual - expected))/np.max(abs(expected)))

def record(key, result, reference, **details):
    actual = result["fields"]
    angles = arrays['angles_deg']
    for pol in ("TE", "TM"):
        arrays[key + "_" + pol] = actual[pol]
        assert actual[pol].shape==angles.shape and np.isfinite(actual[pol]).all()
    diff = {pol:error(actual[pol], reference[pol]) for pol in actual}
    row = dict(key=key, **details, errors=diff, diagnostics=result["diagnostics"], timings=result["timings"])
    rows.append(row)
    (out / "verification.json").write_text(json.dumps(rows, indent=2))
    np.savez_compressed(out / "verification_fields.npz", **arrays)
    print(key, diff, flush=True)

reg = json.loads((base/"fixtures/regular32.json").read_text())
a = np.array(reg['angles_deg'])
arrays["angles_deg"] = a
freq = reg['frequency_ghz']
eps, mu = complex(*reg['eps_r']), complex(*reg['mu_r'])
cen = np.array(reg['circle_center_m'])
ri, ro = reg['radius_core_m'], reg['radius_outer_m']
d = np.array([np.cos(np.deg2rad(a)), np.sin(np.deg2rad(a))])
k = 2*np.pi*freq*1.e9 / C0
# Measure change in the *represented shape*, independently of the polygon's P1 result.
for name,eps1,mu1 in [('lossy_magnetic',eps,mu),('lossless_nonmagnetic',2.2+0j,1+0j)]:
    ref = bare_fields(freq*1.e9,ri,ro,eps1,mu1,a,cen)
    for pol in ref:
        arrays[f'analytic_{name}_{pol}'] = ref[pol]
    for edges in [16,32,64,128]:
        theta=2*np.pi*np.arange(edges)/edges
        unit=np.column_stack((np.cos(theta),np.sin(theta)))
        run=solve(ro*unit+cen,ri*unit+cen,freq,eps1,mu1,a,order=4)
        record(f'facets_{name}_{edges}',run,ref,reference_type='smooth exact circle',order=4,edges=edges)

for name, refinement in [('regular32',16),('asymmetric',64),('near_gap',64)]:
    conf=json.loads((base/f'fixtures/{name}.json').read_text())
    o,c=np.array(conf['outer_ccw']),np.array(conf['core_ccw'])
    ref_file=f'{name}_s{refinement}.npz'
    reference=np.load(base/'reference'/ref_file)
    assert np.array_equal(reference['angles_deg'],a)
    for p,depth in ([(3,0),(4,0),(6,0),(4,1)] if name=='regular32' else [(2,0),(4,0),(6,1),(6,2),(6,3)]):
        calc=solve(o,c,freq,eps,mu,a,order=p,depth=depth,heldout=True)
        record(f'polygon_{name}_p{p}_d{depth}',calc,reference,reference_file=ref_file,order=p,depth=depth)
        if (p,depth)==(4,0) and name in ('asymmetric','near_gap'):
            shift=np.array([.0131,-.0083])
            translated=solve(o+shift,c+shift,freq,eps,mu,a,order=p,depth=depth,heldout=False)
            expected={pol:b*np.exp(2j*k*(shift@d)) for pol,b in calc['fields'].items()}
            record(f'translation_{name}',translated,expected,translation_m=shift.tolist(),
                   reference_type='exact phase transformation of fixed polygon')
