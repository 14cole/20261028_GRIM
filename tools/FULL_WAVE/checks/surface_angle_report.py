"""Summarize complete angular sweep controls. Run from tools/FULL_WAVE."""
import json
from pathlib import Path

ROOT = Path('results')

def read(key):
    return {r['kind']:r for r in map(json.loads,(ROOT/f'angle_{key}.jsonl').read_text().splitlines())}


def build():
    controls = read('direct')
    seen = read('checked')
    rows = list(controls.values())+list(seen.values())
    assert len({(r['cpu'],r['threads'],r['ghz'],r['count']) for r in rows})==1
    first = rows[0]
    text = ['# Interpolation on arbitrary surfaces','',
        f"Linux x64, {first['cpu']}, {first['threads']} thread, {first['ghz']:g} GHz. "
        "Run concurrently with the axial sweep. Timings can vary with contention. "
        "Each row uses two fresh processes. Wall time and CPU seconds include geometry, "
        "assembly, all polarizations, probes, factorization and field reconstruction. "
        "The process peak includes scoring. The reference is a solve on the same mesh "
        "at every requested direction, including exact symmetry reduction. "
        "This isolates angular errors. It does not estimate the physical error of either solution.",
        '',
        f"Use {first['count']} azimuths at 16 degrees elevation on a translated box. "
        "Move one vertex and rotate for the asymmetric case. The magnetic case "
        "has complex relative permittivity and permeability. The loaded case "
        "uses a rotated impedance skin at two azimuths with irregular elevations. "
        "The bistatic case has a fixed transmitter and rotated target. "
        "Pairs in the table are direct / interpolated. Compare all four channels.",
        '',
        '| Model | Currents | Independent looks | Wall s | CPU s | Peak MiB | Worst dB to −40 | Worst weaker dB | Complex error / peak |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,a in controls.items():
        b = seen[name]
        u,v = a['details'],b['details']
        assert u['dof']==v['dof'] and a['reference']==b['reference']
        assert not v['angular']['fallback']
        def pair(key,fmt='.2f'):
            return ' / '.join(format(z[key],fmt) for z in (a,b))
        e = b['direct']
        weak = f"{e['weak_worst_dB']:.3g}" if e['above_floor']<e['looks'] else 'none'
        text.append(f"| {name} | {u['dof']} | {u['independent_looks']} / {v['independent_looks']} "
                    f"| {pair('solve_s')} | {pair('cpu_s')} | {pair('peak_MiB','.1f')} "
                    f"| {e['worst_dB']:.3g} | {weak} | {e['relative_complex_peak']:.3g} |")
    text.extend(['','The JSON records include all held-out errors and stage profiles. '
        'The absolute error divided by the peak is the maximum of the complex differences, '
        'including weak channels. The dB floor for exact zeros is 1e−15 of peak. '
        'Use the separate per-look difference lists for changes exceeding 1 dB.',
        '',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'for method in direct checked; do',
        '  for kind in asymmetric box loaded magnetic bistatic; do',
        '    python -m checks.surface_angles "$method" "$kind"',
        '  done > "results/angle_${method}.jsonl"',
        'done','python -m checks.surface_angle_report','```',''])
    (ROOT/'ANGLES.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    build()
