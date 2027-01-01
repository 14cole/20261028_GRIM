"""Rescore every complex amplitude in the volume symmetry trials."""
import csv
import io
from pathlib import Path

import numpy as np

from .metrics import score
from .rocket_report import read
from .volume_orbits import CASES,MODE,job

ROOT = Path('results')


def values(row):
    x = np.asarray(row['values'])
    assert x.shape==(row['actual'],4,2)
    assert np.isfinite(x).all()
    return x[:,:,0]+1j*x[:,:,1]


def main():
    source = read(ROOT/'orbit_control.jsonl')+read(ROOT/'orbit_fast.jsonl')
    rows = {(row['name'],row['mode']):row for row in source}
    assert len(source)==len(rows)==len(CASES)*len(MODE)
    ref = rows['cube','direct']
    lines = ['# Volume look symmetries and checked sampling','',
             f"Linux x64 on {ref['cpu']}. One worker, one BLAS thread, low priority "
             "on a four-core quota shared with other measurements. Wall seconds "
             "include contention and the sphere comparison. CPU seconds cover the "
             "solver. Peak MiB includes Python. Use a fresh process for each row, "
             f"{ref['ghz']:.8g} GHz and {ref['cells']} cells across the largest dimension.",'',
             "Compare all channels against complete direct solutions on the same grid. "
             "This measures angular reuse. The co-polarized sphere series below also "
             "measures physical error. All bodies have the same translation in meters "
             "(1.3, −0.75, 0.53). See the complex fields in [the controls](orbit_control.jsonl) "
             "and [the tests](orbit_fast.jsonl).",'',
             "* Cube has both electric and magnetic loss. Poles uses a nonmagnetic "
             "cube and includes the vertical direction in four polarization frames.",
             "* Turned has a full permittivity tensor on a rectangular solid. Skew also "
             "has a permeability gradient. Graded combines that gradient and a diagonal "
             "tensor on one elevation cut. Sphere has a faceted boundary and a scalar dielectric.",'',
             "Direct solves every ray. Sample uses the original shifted periodic grid "
             "with additional requested rays. Fold uses only discrete material symmetries. "
             "Both combines a periodic grid through the axes and symmetry checks. "
             "Solved counts all evaluated directions including extra checks. Multiply "
             "by two for right-hand sides.",'',
             "Compare maximum absolute differences in dB through 40 dB below each "
             "control peak and below that threshold. Give the maximum complex change "
             "divided by the control peak. For dB only, use a floor of 1e−15 times "
             "peak at a null. See [every change above 1 dB](orbit_exceptions.csv).",'',
             '| Target | Mode | Group | Requested | Solved | Held partners | Wall s | CPU s | MiB | Residual | Worst dB | Weaker dB | ΔF / peak |',
             '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    output = io.StringIO()
    writer = csv.writer(output,lineterminator='\n')
    writer.writerow(['name','mode','az_deg','el_deg','channel','reference_m','computed_m',
                     'change_db','abs_change_over_peak'])
    checks = []
    rejected = []
    for name in CASES:
        base = rows[name,'direct']
        reference = values(base)
        peak = float(abs(reference).max())
        args = job(name,base['count'],base['cells'],base['ka'])
        az,el = args['azimuths'],args['elevations']
        for mode in MODE:
            row = rows[name,mode]
            assert row['cpu']==ref['cpu'] and row['threads']==1
            assert all(row[key]==ref[key] for key in ('system','ghz','count','ka','cells'))
            d = row['detail']
            assert d['method']=='volume' and d['dof']==base['detail']['dof']
            sym = d.get('volume_symmetry',{})
            ang = d.get('angular',{})
            logs = sym.get('batches',[])
            assert bool(sym)==MODE[mode][0]
            assert bool(ang)==MODE[mode][1]
            if ang and ang['fallback']:
                rejected.append(f'{name} {mode} sampling')
            for item in logs:
                if item['held']:
                    checks.append(item['relative_peak'])
                if item['fallback']:
                    rejected.append(f'{name} {mode} symmetry')
            actual = d.get('independent_looks',ang.get('evaluated_looks',row['actual']))
            held = sum(item['held'] for item in logs)
            y = values(row)
            s = score(y,reference)
            lines.append(f"| {name} | {mode} | {sym.get('order','–')} | {row['actual']} | "
                         f"{actual} | {held} | {row['seconds']:.3f} | {row['cpu_s']:.3f} | "
                         f"{row['peak_MiB']:.1f} | {d['relative_residual']:.3g} | "
                         f"{s['worst_dB']:.5g} | {s['weak_worst_dB']:.5g} | "
                         f"{s['relative_complex_peak']:.4g} |")
            db = 20*np.log10(np.maximum(abs(y)/peak,1.e-15)/np.maximum(abs(reference)/peak,1.e-15))
            for i,j in np.argwhere(abs(db)>1.):
                writer.writerow([name,mode,az[i//len(el)],el[i%len(el)],('VV','HH','VH','HV')[j],
                                 abs(reference[i,j]),abs(y[i,j]),db[i,j],abs(y[i,j]-reference[i,j])/peak])
    lines += ['',f"The largest checked partner discrepancy was {max(checks):.5g} of peak. "+
              ("Checks failed on "+', '.join(rejected)+'.' if rejected else "All partner and sampling checks passed."),'',
              '## Exact sphere comparison','',
              'Use the dielectric sphere series for both co-polarized channels. The '
              'cross terms vanish in the series. Give their largest computed amplitude in meters.','',
              '| Mode | Worst dB | Complex error / peak | Cross term m |',
              '|:---|---:|---:|---:|']
    for mode in MODE:
        row = rows['sphere',mode]
        s = row['mie']
        lines.append(f"| {mode} | {s['worst_dB']:.7g} | {s['relative_complex_peak']:.6g} | "
                     f"{row['cross_m']:.6g} |")
    lines += ['','## Repeat from tools/FULL_WAVE','','~~~bash',
              'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for name,modes in [('control','direct sample'),('fast','fold both')]:
        lines += ['(',f'  for mode in {modes}; do',f'    for name in {" ".join(CASES)}; do',
                  '      nice -n 19 python -m checks.volume_orbits "$mode" "$name" || exit',
                  '    done','  done',f') >results/orbit_{name}.jsonl']
    lines += ['python -m checks.volume_orbit_report','~~~','']
    (ROOT/'orbit_exceptions.csv').write_text(output.getvalue(),encoding='utf8')
    (ROOT/'VOLUME_ORBITS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    main()
