"""round_survey.py CHECKOUT CODEX_R11 trial|none CASES: the round body that GRIM finds in Codex's one-piece mock-ups (R11), its largest radius against the cylinder it was made of.
CASES: "wrong" = the 31 named in Codex's table, or FIRST-LAST of the other one-piece ones. "trial" applies the change `choice` of the fifth round (fixed.py) in memory."""
import os, sys, csv, time
sys.dont_write_bytecode = True
tree, codex, what, cases = sys.argv[1:5]; here = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../fifth_round/scripts/po_solids'))
sys.path[:0] = [here, tree, tree+'/tools/GHOST']; sys.argv = ['x', tree]
import numpy as np
from GRIM_Backend.po.calculation import round_body as rb, mesh_estimate as m
if what == 'trial':
    import fixed; fixed.use('choice')
sys.path.insert(0, codex); import shapes
known = [int(r['case']) for r in csv.DictReader(open(codex+'/dispatch.csv'))]
if cases == 'wrong': cases = known
else:
    first, last = map(int, cases.split('-')); cases = [i for i in range(first, last+1) if i % 4 < 2 and i not in known]
start = time.time(); wrong = none = small = 0; far = []; longest = 0.
for i in cases:
    t, _tips, rot, move, info = shapes.fixture(i); p = t @ rot.T + move
    if info['binary32']: p = p.astype('f4').astype(float)
    a = time.time(); body = rb.find_round_body(m.MeshShape(m.to_axis_frame(p)).triangles); longest = max(longest, time.time()-a)
    if body is None: none += 1; continue
    error = 100*(body.outline[:, 0].max()/info['radius_m']-1); wrong += error > 1; small += error < -1
    if abs(error) > 1: far.append(f'{i}: {error:+.0f}%')
print(f'{tree[-4:]} {what}: {len(cases)} meshes, radius more than 1% too large in {wrong}, too small in {small}, no round body in {none}; longest search {longest:.1f} s, all {time.time()-start:.0f} s; {far[:12]}')
