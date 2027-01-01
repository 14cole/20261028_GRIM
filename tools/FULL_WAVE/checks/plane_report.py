"""Build the plane reflection study from independent periodic-cell trials."""
from pathlib import Path

from .plane_prism import STACKS
from .rocket_report import read


def write():
    rows = read(Path('results/plane_prism.jsonl'))
    groups = {(v['name'],v['depth'],v['side']):v for v in rows}
    assert len(groups)==len(rows)==len(STACKS)*12
    assert all(v['threads']==1 and v['system']=='linux' and v['samples']==432 for v in rows)
    cpu, = {v['cpu'] for v in rows}
    lines = ['# Phase and magnitude in a physical backed layer','',
        'A planar, periodic square of two triangular prisms isolates tangential and '
        'through-thickness resolution. Identify all edges across translations with the '
        'appropriate plane-wave phase. Constrain the top trace to the exact edge integrals '
        'of two plane waves normalized to unit power, then add the outgoing admittance for '
        'both. Solve all interior edge equations. This only tests two exterior orders. '
        'Real curvature, an exterior integral equation and rim fields are absent.','',
        'Use a metal base and list layers from the metal to air. Thickness d is in '
        'free-space wavelengths. For each incidence angle from 0 to 85 degrees in steps '
        'of 5, take local bearings from 0 to 165 degrees in steps of 15. Compare TE and '
        'TM complex tangential reflections at the air interface. The analytic solution '
        'uses the exact axial wavenumber, including decay. The depth control applies '
        'linear interpolation only through the layer with exact lateral wavenumber. '
        'The full test uses the three-dimensional edge element on each prism.','',
        f'Linux x64 on {cpu}, four-core quota, one low-priority worker '
        'during a separate coating run. Wall time includes exact transfer, depth control, '
        'element matrices, periodic constraints, solves and checks. Peak process MiB '
        'includes prior cells in the same process.','',
        '| Case | d | εᵣ | μᵣ |','|:---|---:|---:|---:|']
    for name in STACKS:
        for d,e,f,m,g in groups[name,1,.16]['layers']:
            lines.append(f'| {name} | {d:.7g} | {e:g}{f:+g}j | {m:g}{g:+g}j |')
    worst = max(rows,key=lambda v:v['normal'])
    lines += ['','## Axial control and physical cells','',
        'n counts equal intervals per material in the normal direction. h is the '
        'longest surface edge in wavelengths. Depth gives the maximum absolute change '
        'of the complex co-polar reflection between the 1-D finite element and the '
        'exact transfer. Lateral compares the cell to the 1-D element. Total compares '
        'the cell to exact transfer. Cross reports the largest spurious cross-polar '
        'amplitude in power-normalized coordinates. Angles identify the worst total '
        'sample by incidence, bearing and polarization. dB is the worst magnitude '
        'change through the −40 dB floor relative to unit incident amplitude. Weak '
        'counts the remaining co-polar samples. All errors are maxima.','',
        f"The largest cell disagreement with the 1-D finite element at normal incidence "
        f"was {worst['normal']:.4g}. The largest normalized output singular value "
        f"was {max(v['maximum'] for v in rows):.12g}, and the largest absolute "
        f"equation residual was {max(v['residual'] for v in rows):.4g}.",'',
        '| Case | n | h | Depth | Lateral | Total | Cross | Angles | dB | Weak | Weak dB | s | MiB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|']
    for r in rows:
        lines.append(f"| {r['name']} | {r['depth']} | {r['side']} | {r['through_error']:.4g} | "
            f"{r['polar_error']:.4g} | {r['trace_error']:.4g} | {r['cross']:.4g} | "
            f"{r['theta']:g}°, {r['bearing']:g}° {r['pol']} | {r['worst_dB']:.4g} | "
            f"{r['samples']-r['band']} | {r['weak_dB']:.4g} | {r['seconds']:.5f} | {r['peak_MiB']:.1f} |")
    a,b = [groups['resonant',n,.16] for n in (1,8)]
    c,d = [groups['air',8,h] for h in (.16,.04)]
    lines += ['','## Interpretation','',
        f"The resonant stack with one interval missed complex reflection by {a['trace_error']:.4g} "
        f"despite a maximum magnitude discrepancy of {a['worst_dB']:.4g} dB. "
        f"Eight intervals gave {b['trace_error']:.4g}. On air with eight intervals the "
        f"two surface resolutions 0.16 and 0.04 gave {c['trace_error']:.4g} and "
        f"{d['trace_error']:.4g}. The largest discrepancy was at {c['theta']:g}° incidence. "
        'Both the phase and the tangential approximation matter at grazing angles. '
        'A check of the normal direction alone cannot establish RCS accuracy.','',
        '## Repeat','',
        'Retained [individual records](plane_prism.jsonl).','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'nice -n 19 python -m checks.plane_prism >results/plane_prism.jsonl',
        'python -m checks.plane_report','python -m unittest checks.test_plane_prism','~~~','']
    Path('results/PLANE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
