"""Replay post-plan elapsed-time estimates from preserved solver diagnostics."""
from pathlib import Path
from statistics import median
from fullwave.forecast import surface_seconds
from .compact_report import collect


SOURCES = ['rocket_standard','rocket_reference','shared_pec','shared_loaded','loaded_dense',
           'loaded_standard','loaded_fine','layer_survey','rocket_10_spill','ax10']


def replay(row,media):
    d = row['details']
    looks = (d.get('angular_plan') or {}).get('estimated_looks',d['independent_looks'])
    return surface_seconds(d['dof'],d['rows'],d['sizes'],looks,row['threads'],
                           row['options'].get('quality')=='fine',d['algorithm'],
                           row['options'].get('precision','auto'),media)


def main():
    first = collect(SOURCES[0])[0]
    text = ['# Surface time estimate calibration','',
        f"Linux x64, {first['cpu']}, {first['threads']} threads. Replay the post-mesh "
        "prediction on the saved 100 inch rocket measurements. This is retrospective "
        "calibration. Preflight had already built the mesh, so compare predictions to "
        "reported wall seconds minus the mesh stage. The MiB columns are the original "
        "planning allowance and actual process peak. Timing calibration does not change "
        "memory checks or incorporate future optimizations.",'',
        'The last column is the largest VV or HH dB change down to 40 dB below the '
        'control peak. The control is the named field file in each JSON record and '
        'varies by run. A dash means no comparison. The residual is the linear solve '
        'check, projected for compressed runs. For physical limitations and complete '
        'run commands see [PEC](ROCKET.md), [large PEC](LARGE_PEC.md), '
        '[loaded skin](COATING.md) and [projection work](SHARED.md).','',
        '| Record | GHz | Method | Old s | Revised s | Measured s | Revised / actual | Plan MiB | Peak MiB | Residual | Δ dB |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    old,new = [],[]
    for name in SOURCES:
        for r in collect(name):
            assert r['cpu']==first['cpu'] and r['threads']==first['threads']
            d = r['details']
            previous = d['estimated_seconds']
            actual = r['seconds']-d['mesh_seconds']
            estimate = replay(r,2 if name=='layer_survey' else 1)
            error = '–' if 'worst_dB' not in r else f"{r['worst_dB']:.4g}"
            old.append(abs(previous/actual-1))
            new.append(abs(estimate/actual-1))
            text.append(f"| [{name}]({name}.jsonl) | {r['ghz']:g} | {d['algorithm']} "
                        f"| {previous:.1f} | {estimate:.1f} | {actual:.1f} "
                        f"| {estimate/actual:.2f} | {d['estimated_bytes']/2**20:.0f} "
                        f"| {r['peak_MiB']:.0f} | {d['relative_residual']:.4g} | {error} |")
    text.extend(['',f"Across these {len(old)} records, median absolute fractional time error "
        f"went from {median(old):.1%} to {median(new):.1%}. Maximum error went from "
        f"{max(old):.1%} to {max(new):.1%}.", '',
        'Reproduce with `python -m checks.forecast_report`. The coefficients are in '
        '`fullwave/forecast.py`. This calibration excludes cyclic, volume, hybrid, '
        'off-core dense and interior-constrained runs. Additional disk transfers, '
        'angle checks, fallback, slow or competing BLAS workers, high numerical ranks, '
        'many interfaces and difficult near pairs can all increase cost.',''])
    Path('results/FORECAST.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
