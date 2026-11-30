"""Write inspected numerical tables from saved fields and metadata."""
import json
from pathlib import Path
R=Path(__file__).resolve().parent
s=json.loads((R/'rescore.json').read_text())
def fmt(e): return ' / '.join(f'{e[p]:.3g}' for p in ['TE','TM'])
def row(a): return '| '+' | '.join(map(str,a))+' |'
def stat(k): return json.loads((R/'results'/k/'record.json').read_text())
lines=['# Independent Galerkin references for both 15 GHz cases','',
'Both 15 GHz fixtures now have a reference from a different numerical method. I constructed conforming fixed-order Galerkin meshes on the physical straight edges using the original conductor coordinates in metres. The reference solver was GHOST Dense at the survey baseline. Each run computed all 180 monostatic views and both polarizations in a fresh, one-thread Linux process. Every field is accompanied by its literal input and discrete solver quality record. The survey uses different boundary equations, quadrature and testing. The references share the geometry, physical phasor convention, double precision and computer.','',
'Refinement changes the largest element length and the geometric progression into original tips. On the twin both facing edges are split at opposite-tip projections and divided more finely than remote edges. The gap stays at 0.30 mm and overlap at 35 mm. Separate quadratic (P2) meshes and shifted refinement ratios check sensitivity to basis and partition. Reference-to-reference differences quantify observed spread rather than a rigorous upper bound.','',
'## All shipping and candidate jobs rescored','',
'Error is the largest absolute complex-field difference divided by the independent reference peak per polarization. Columns show TE / TM. An explicit Nyström field can be scored even if the prototype has no supported acceptance check. S and B denote the scaled shipping policy and P2/P3-publish-P3 comparison respectively.','',
row(['Survey job','Notch at 15 GHz','Twin at 15 GHz']),row(['---','---:','---:'])]
for sh in ['ghost_S_#_15_1e-3','ghost_S_#_15_1e-4','ghost_B_#_15_1e-3','ghost_B_#_15_1e-4',*[f'nystrom_#_15_{lev}' for lev in ['6_6','8_8','8_12','12_16','16_20']]]:
    vals=[]
    for c in ['notch','twin']:
        q=s[c]['claude'][sh.replace('#',c)]
        vals.append(fmt(q['error']) if q['published'] else 'refused')
    lines.append(row([sh.replace('_#_15_',' ').replace('_',' '),*vals]))
lines+=['','## Reference sequences','',
'h is the nominal elements per free-space wavelength. d is the maximum endpoint grading steps and r their geometric ratio. On the twin, face element length is at most the physical gap divided by g. The default minimum endpoint spacing is 60 nanometres. A floor suffix gives a smaller value in metres. Smaller requested points are omitted. P3 and P2 are cubic and quadratic Galerkin. For each fixture compare to the row marked ref. Time starts at geometry writing, includes parsing, assembly, factorization, both channels, output fields and numerical checks, and omits Python startup. Other experiments ran concurrently. Peak RSS is for the process including mapped numerical libraries.','',
row(['Fixture / partition','Panels','Unknowns per channel','Peak MiB','Wall s','Difference from selected reference, TE / TM']),row(['---','---:','---:','---:','---:','---:'])]
for c,v in s.items():
    for k in sorted(v['refinements'],key=lambda k:(stat(k)['degree'],stat(k)['ppw'],stat(k)['depth'])):
        m=stat(k)
        lines.append(row([k+ (' (ref)' if k==v['reference'] else ''),m['panel_count'],m['dense_largest_system'],f"{m['peak_mib']:.0f}",f"{m['elapsed_seconds']:.1f}",fmt(v['refinements'][k])]))
lines+=['','## Refinement indicators using independent fields','',
'Each ratio divides independently measured finer-field error by the coarse-to-fine change. Errors and changes use their respective reference/finer peak as in the reviewed survey. The original 16 simultaneous-order-and-depth records exclude (12,16) to (16,20) because the latter served as the scoring reference. This table includes that next step.','',
row(['Nyström pair','Notch ratio TE / TM','Twin ratio TE / TM']),row(['---','---:','---:'])]
for k in s['notch']['nystrom_refinement_pairs']:
    lines.append(row([k,*[fmt(s[c]['nystrom_refinement_pairs'][k]['fine_error_over_change']) for c in ['notch','twin']]]))
lines+=['','## Independent interpretation','',(R/'interpretation.txt').read_text().strip(),'','## Reproduction','',
'From this directory, point GRIM_ROOT at an export of 0ebf027 containing tools and GRIM_Backend. The original jobs use the shipping project requirements on Linux. The score command takes the methods-survey results/jobs from 0914b0a. Geometry validation checks closed loops, solver panel and basis counts, distance to original edges, perimeter, angular grid and the discrete gate.','',
chr(96)*3+'sh','export GRIM_ROOT=/path/to/main-0ebf027','sh run.sh','sh refine.sh','sh sensitivity.sh','sh recover.sh','python verify.py --out geometry-check.json',f"python score.py /path/to/methods-survey/results/jobs --notch {s['notch']['reference']} --twin {s['twin']['reference']}",'python make_report.py',chr(96)*3,'']
(R/'REPORT.md').write_text('\n'.join(lines))
