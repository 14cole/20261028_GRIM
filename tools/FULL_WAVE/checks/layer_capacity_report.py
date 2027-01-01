"""Compare an incomplete mesh count with two actual full preflights."""
from pathlib import Path

import numpy as np

from .rocket_report import read

ROOT = Path('results')


def main():
    rows = read(ROOT/'layer_capacity.jsonl')
    assert [r['ghz'] for r in rows]==[3,4,6,8,10,10]
    full = {r['ghz']:r for r in read(ROOT/'large_plans.jsonl') if r['label']=='bevel'}
    first = rows[0]
    assert full[10]['case']=='refused'
    assert f"{rows[-2]['guess']:,}" in full[10]['reason']
    text = ['# Physical coating beyond the full surface mesh limit','',
            'Use the [100 inch body](DESKTOP.md) with the physical layer. Cover the '
            'conductor with 2 mm of material of relative permittivity 2.72 − 0.08j '
            'and relative permeability 1.15 − 0.02j. Use the survey settings with '
            'flat caps on the sharp ridges, then try one coarser spacing. The public '
            'solver stopped before meshing the 10 GHz model with this message.','',
            '> '+full[10]['reason'],'',
            '## Measured wedge sizes','',
            f"Linux x64, {first['cpu']}, four-core quota. One low-priority BLAS "
            'thread with other work in progress. Wall seconds, process CPU seconds '
            'and peak RSS cover input, scene setup, clearance detection, meshing one '
            'of eight sectors and making estimates. No field was computed. The area '
            'screen uses the total interface area. It does not count traces on the '
            'finished mesh. F is the actual face count of one wedge of the remeshed '
            'metal support before fitting. There are 3/2 edges per triangle after '
            'replication. Use one electric current on each metal edge, plus one electric '
            'and one magnetic current on a matching copy of the skin. Thus the count '
            'is 8 × F × 9/2, before any extra faces at beveled ridges.','',
            '| GHz | Spacing λ | Side mm | Area screen | F | Base currents | Wall s | CPU s | MiB |',
            '|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        assert r['threads']==1 and r['cpu']==first['cpu'] and r['model_threads']==4
        assert r['base_dof']==r['faces']*36 and r['order']==8
        text.append(f"| {r['ghz']:g} | {r['spacing']:g} | {1e3*r['target_m']:.5f} | "
                    f"{r['guess']:,} | {r['faces']:,} | {r['base_dof']:,} | "
                    f"{r['seconds']:.2f} | {r['cpu_seconds']:.2f} | {r['peak_MiB']:.1f} |")

    def nominal(r):
        return next(p for p in r['plans'] if p['leaf']==r['nominal_leaf'])

    def minimum(r):
        return min(r['plans'],key=lambda x:x['minimum_with_disk'])

    text += ['','## Cost model check','',
            'Approximate the four one-dimensional representations by equally sized '
            'systems, each with one eighth of the unknowns. A fifth system, used twice, '
            'has a quarter. Ignore the small imbalance due to rows on symmetry planes. '
            'Compare this model with the actual completed **plans** using the full '
            'capped mesh and symmetry. Show signed percent differences relative to '
            'those plans. Min RAM refers to the solver’s budget for active panels '
            'with paging. The rank-dependent memory and disk sizes and the four-thread '
            'run time are estimates in both cases.','',
            '| GHz | Full currents | Δ currents | Δ seconds | Δ min RAM | Δ RAM | Δ disk |',
            '|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows[:2]:
        d, = full[r['ghz']]['plans']
        np.testing.assert_allclose(r['target_m'],d['target_m'],rtol=2.e-14)
        assert d['dof']>=r['base_dof']
        x,y = nominal(r),d['hierarchy']
        assert x['leaf']==y['leaf'] and x['tolerance']==y['tolerance']
        pairs = [(r['base_dof'],d['dof']),(r['model_seconds'],d['estimated_seconds'])]
        pairs.extend((x[k],y[k]) for k in ('minimum_with_disk','estimate','disk'))
        text.append(f"| {r['ghz']:g} | {d['dof']:,} | "+
                    ' | '.join(f'{100*(a/b-1):+.3f}%' for a,b in pairs)+' |')

    text += ['','## Forecasts at the measured mesh sizes','',
            f"Use {first['looks']} symmetry-reduced look directions for the full sweep, "
            f"four workers, {first['media']} wave regions, symmetric storage, complex64, "
            f"tolerance {nominal(first)['tolerance']:.1g} and {first['nominal_leaf']} "
            'currents per leaf. GB means decimal gigabytes. Disk assumes ordinary '
            'storage before the optional packing savings. Also show the leaf with '
            'the smallest planned RAM minimum among '+
            ', '.join(str(x['leaf']) for x in first['plans'])+
            '. Changing the leaf can also change interpolation ranks and total work.','',
            '| GHz | Spacing λ | Hours | RAM GB | Min GB | Disk GB | Smallest min GB | Leaf there |',
            '|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        x,y = nominal(r),minimum(r)
        text.append(f"| {r['ghz']:g} | {r['spacing']:g} | {r['model_seconds']/3600:.3f} | "
                    f"{x['estimate']/1e9:.3f} | {x['minimum_with_disk']/1e9:.3f} | "
                    f"{x['disk']/1e9:.3f} | {y['minimum_with_disk']/1e9:.3f} | {y['leaf']} |")
    text += ['',
             'The public mesh guard is an implementation limit. Even where this '
             'one-wedge calculation finishes, it does not check the final bevel, '
             'surface intersections, symmetry of the current basis, quadrature or '
             'field accuracy. Future changes to compression or the mesher can change '
             'all forecasts. These are resource planning numbers, with no measured '
             'full solve at 10 GHz for this physical coating.','',
             '## Reproduce from tools/FULL_WAVE','',
             'Regenerate `large_plans.jsonl` following [DESKTOP](DESKTOP.md). Then run','',
             '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             '(','  for ghz in 3 4 6 8 10; do',
             '    nice -n 19 python -m checks.layer_capacity "$ghz" || exit','  done',
             '  nice -n 19 python -m checks.layer_capacity 10 --spacing .24',
             ') >results/layer_capacity.jsonl','python -m checks.layer_capacity_report','~~~','']
    (ROOT/'LAYER_CAPACITY.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
