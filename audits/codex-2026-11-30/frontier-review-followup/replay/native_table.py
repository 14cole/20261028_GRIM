"""Insert the native ladder field comparisons into the review."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent
s=json.loads((root/'results/independent/summary.json').read_text())
assert len(s)==6
def mx(z):return max(z.values())
f=["## Separate native Galerkin checks","", "I rebuilt all six separated cases with independent P2 and P3 boundary meshes on the exact polygons. Each of 18 fresh jobs used the production native dense path, fixed input edge segments, its quality and condition gates, and 180 complex monostatic angles in both channels. The three meshes used P2 at 12 panels per wavelength and seven corner layers, P3 at 10 and eight layers, and P3 at 16 and eleven layers. Their corner ratios were 0.55, 0.50 and 0.54. The fine P3 fields are the comparison below. Columns give the larger of the two polarization differences, divided by the fine P3 peak in each polarization. P2 and P3 spreads include different mesh density and basis degree and are empirical.","","| Case | Coarse P2 to fine P3 | Coarse P3 to fine P3 | Survey monolithic Nyström to fine P3 | Claude maps at 1e−4 to fine P3 |","|---|---:|---:|---:|---:|"]
for name,r in s.items():
    q=r['jobs'].get('tmap_1e-4')
    cols=[name.replace('_',' / ')+' GHz',f"{mx(r['p2_spread']):.3g}", f"{mx(r['p3_spread']):.3g}",f"{mx(r['survey_mono_vs_our']):.3g}",f"{mx(q):.3g}" if q else "refused"]
    f.append('| '+' | '.join(cols)+' |')
    if q:assert mx(q)<.0001
    assert mx(r['jobs']['ghost_1e-3'])<.001
f+=["","All six shipping fields at 1e−3 remain within that target. All five tight-returning local-map fields remain within 1e−4 of our independently constructed fine P3 results. The near pair again has no tight return. The lower-resolution P2 control is coarser still; on some cases its difference exceeds the study's optional 0.2×target limit for calling a single-code reference sufficient. We give the actual spreads and independent-operator differences. These fields strengthen the six-fixture numerical finding and establish no general error bound.",""]
p=root/'REVIEW.md';a=p.read_text().split("## Separate native Galerkin checks")[0].split("## Reproduction")[0].rstrip();b=p.read_text().split("## Reproduction",1)[1];p.write_text(a+'\n\n'+'\n'.join(f)+'\n## Reproduction'+b)
