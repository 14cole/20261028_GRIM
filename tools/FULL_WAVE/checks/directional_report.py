"""Report all discrepancies including deep nulls for the world-coordinate laws."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
from .directional import CASES,FREQUENCY,RADIUS,THETA
from .ring_runs import LEVELS

ROOT = Path("results")


def read(suffix):
    with (ROOT/f'directional_{suffix}.jsonl').open(encoding='utf-8') as f:
        return [json.loads(line) for line in f]


def choice(r):
    return r.get('reduction','off')


def report(extra):
    rings = read('ring')
    tests = [r for suffix in [*CASES,'sym','64',*extra] for r in read(suffix)]
    if len(rings)!=3*len(CASES) or len(tests)<18:
        raise ValueError('Complete all test sweeps before writing this report')
    if any(r['case']!='triangle' for r in tests):
        raise ValueError('Unexpected refusal')
    assert all(r['cpu']==rings[0]['cpu'] and r['threads']==1 and r['system']=='linux'
               for r in rings+tests)
    assert all(r['ghz']==FREQUENCY for r in rings+tests)
    with (ROOT/'directional_misses.csv').open('w',newline='',encoding='utf-8') as stream:
        f = csv.writer(stream,lineterminator='\n')
        f.writerow(['model','sides','quality','minimum','reduction','dof','polar_deg',
                    'channel','signed_dB','below_floor','absolute_field_difference_m'])
        for row in tests:
            for miss in row['misses']:
                f.writerow([row['name'],row['sides'],row['quality'],row['minimum'],choice(row),
                           row['details']['dof'],miss['theta'],miss['channel'],miss['signed_dB'],
                           miss['weak'],miss['delta_m']])

    content = []
    line = content.append
    line('# Directional and graded surface laws')
    line('')
    line(f"Linux x64, {rings[0]['cpu']}, one thread per fresh process on a four-core host. "
         "The tests overlapped other numerical sweeps. Wall seconds and peak process RSS "
         "apply to these runs only. Compare accuracy directly. The loads on the processor "
         "differ, so avoid inferring a speed ratio.")
    line('')
    line(f"Every model uses {FREQUENCY} GHz, zero azimuth and {len(THETA)} polar angles "
         f"from {THETA[0]:g}° to {THETA[-1]:g}° in {THETA[1]-THETA[0]}° steps. "
         "The three-dimensional solver uses planar triangles on a polygonal input. "
         "The separate meridian solver uses exact revolutions for the same nominal dimensions. "
         "The comparison includes the effect of approximating the circles with polygons.")
    line('')
    line("All impedances are in ohms. The disk is a free sheet in the xy plane with radius "
         f"R = {1.e3*RADIUS:g} mm. At the position p = (x,y,0) its law is "
         "(45+12j) I + (155+35j) p pᵀ/R². The drum is an opaque cylinder of radius 45 mm "
         "with half height h = 55 mm. At axial coordinate z its x and y principal values "
         "are 75+25j + (30+8j) z/h. Its axial value is 145+55j − (25+10j) z/h. The input "
         "interpolation knots extend beyond both caps to cover the fitted points. The bonded "
         "case joins the drum to the part of the disk outside it.")
    line('')
    line('## Independent meridian controls')
    line('')
    line("Use the [Fourier Galerkin method](RINGS.md). In its own local meridian and azimuth "
         "axes the law is diagonal. Integrate the two principal values separately. The magnetic "
         "entry in one direction uses the auxiliary admittance for the perpendicular direction. "
         "The two cross blocks are transposes. This assembly has no Cartesian tensor projection "
         "or triangular basis. These are numerical convergence checks with shared boundary "
         "conditions. The maximum change compares each coarser response to the next finer one. "
         "The last harmonic ratio checks truncation. Neither is a rigorous bound.")
    line('')
    line('| Model | Level | Elements | Rank per mode | s | MiB | Last / peak | Coarser change dB | Weak change dB |')
    line('|:---|:---|---:|---:|---:|---:|---:|---:|---:|')
    for r in rings:
        q = r['previous']
        assert r['level'] in LEVELS
        change = f"{q['worst_dB']:.5g} | {q['weak_worst_dB']:.4g}" if q else '– | –'
        line(f"| {r['name']} | {r['level']} | {r['elements']} | {r['rank']} | "
             f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} | {r['last_relative']:.3g} | {change} |")
    line('')
    line('## Three-dimensional solutions against tight')
    line('')
    line("VV and HH use the joint reference peak and a floor 40 dB down. "
         "Weak counts are below the floor. A dash means no samples. "
         "Complex is the largest copolar field difference over the peak reference magnitude. "
         "Symmetry of the reference forces both cross channels to vanish. Report maximum "
         "cross leakage in meters. See [every error over 1 dB](directional_misses.csv) for "
         "signed values, including weak looks. The minimum sets the reference area target "
         "before remeshing. Symmetry can change the mesh. The standard minimum is 2600. "
         "Auto selects cyclic sectors when the signed rotation preserves the full load. "
         "Mirror uses the reflection route. Off uses the entire unstructured matrix. "
         "Smooth interprets the polygon vertices as points on circles, keeping the meridian. "
         "Sides is always the input count. Sectors is the rotational order for auto and smooth.")
    line('')
    line('| Model | Sides | Quality | Min | Reduction | Sectors | Currents | Wall s | MiB | Through floor | Within 1 dB | >3 | Worst dB | Weak | Weak worst dB | Complex | Cross m |')
    line('|:---|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for model in CASES:
        for r in tests:
            if r['name']!=model:
                continue
            d = r['details']
            nweak = r['looks']-r['above_floor']
            worst = f"{r['weak_worst_dB']:.5g}" if nweak else '–'
            line(f"| {model} | {r['sides']} | {r['quality']} | {r['minimum']} | {choice(r)} | "
                 f"{d['sectors']} | {d['dof']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                 f"{r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | "
                 f"{r['worst_dB']:.5g} | {nweak} | {worst} | "
                 f"{r['relative_complex_peak']:.4g} | {r['cross_m']:.4g} |")
    line('')
    worst = max(tests,key=lambda q:q['worst_dB'])
    miss = max((m for m in worst['misses'] if not m['weak']),key=lambda m:abs(m['signed_dB']))
    line(f"The largest error through the floor was {miss['signed_dB']:+.3f} dB at "
         f"{miss['theta']:g}° in {miss['channel']} on the {worst['name']} model with "
         f"{worst['details']['dof']} currents. The maximum complex change there was "
         f"{100*worst['relative_complex_peak']:.3f}% of peak. The junction "
         "warning is global. It does not locate the error by angle.")
    smooth = [r for r in tests if choice(r)=='smooth']
    if smooth:
        line('')
        line('## Effect of specifying a circular cross section')
        line('')
        line("Repeat the automatic solve on the same input with smooth_rings enabled. "
             "Sag is the maximum radial deficit in mm from the circle through the vertices. "
             "Phase is twice the sizing wavenumber times sag. It is a geometry diagnostic. "
             "The field also depends on the currents, especially near a null. Use this "
             "setting only when the intended surface is round.")
        line('')
        line('| Model | Input sides | New sides | Old sag mm | New sag mm | Old phase rad | New phase rad | Old worst dB | New worst dB |')
        line('|:---|---:|---:|---:|---:|---:|---:|---:|---:|')
        for r in smooth:
            g = r['details']['rings']
            before, = [q for q in tests if q['name']==r['name'] and q['minimum']==r['minimum']
                       and q['sides']==r['sides'] and q['quality']==r['quality'] and choice(q)=='auto']
            line(f"| {r['name']} | {r['sides']} | {g['mesh_sides']} | {1.e3*g['input_sag_m']:.5g} | "
                 f"{1.e3*g['mesh_sag_m']:.5g} | {g['input_phase_rad']:.5g} | {g['mesh_phase_rad']:.5g} | "
                 f"{before['worst_dB']:.5g} | {r['worst_dB']:.5g} |")
    line('')
    line('## Reproduce from tools/FULL_WAVE')
    line('')
    line('Run each stage in sequence. All controls are generated locally.')
    line('')
    line('''```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for name in disk drum bonded; do
  for level in medium fine tight; do
    nice -n 15 python -m checks.directional "$name" --level "$level" || exit
  done
done >results/directional_ring.jsonl
for name in disk drum bonded; do
  for minimum in 500 1200 2600; do
    nice -n 15 python -m checks.directional "$name" --minimum "$minimum" || exit
  done >"results/directional_${name}.jsonl"
done
for reduction in auto mirror; do
  for name in disk drum bonded; do
    nice -n 15 python -m checks.directional "$name" --minimum 2600 --reduction "$reduction" || exit
  done
done >results/directional_sym.jsonl
for name in disk bonded drum; do
  nice -n 15 python -m checks.directional "$name" --sides 64 --minimum 2600 --reduction auto || exit
done >results/directional_64.jsonl''')
    for suffix in extra:
        for i,r in enumerate(read(suffix)):
            line(f"nice -n 15 python -m checks.directional {r['name']} --sides {r['sides']} "
                 f"--minimum {r['minimum']} --quality {r['quality']} --reduction {choice(r)} "
                 f"{'>>' if i else '>'}results/directional_{suffix}.jsonl")
    line(('python -m checks.directional_report '+' '.join(extra)).strip())
    line('python -m unittest checks.test_trace_law checks.test_ring_trace')
    line('```')
    (ROOT/'DIRECTIONAL.md').write_text('\n'.join(content)+'\n',encoding='utf-8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('extra',nargs='*')
    report(parser.parse_args().extra)
