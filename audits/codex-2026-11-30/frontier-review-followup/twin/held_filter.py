"""Transfer diagnostic: measure actual h/g on the held coating, without recomputing its fields."""
from pathlib import Path
import json,os,sys
from unittest.mock import patch
import numpy as np
root=Path(__file__).resolve().parent
survey=Path(os.environ.get('SURVEY',root.parent/'claude/audits/claude-2026-11-30/frontier-review')).resolve()
os.environ.setdefault('GRIM_ROOT',str(root.parent/'main'))
key=sys.argv[1]
gap={'star':.0004,'gap01':.0001,'gap002':.00002}[key]
os.environ['HELD_GAP']=str(gap)
sys.path[:0]=[str(survey),str(survey.parents[1]/'claude-2026-11-29/discretization-study')]
import methods, t1_fixture as h
from ghost_backend.twod import solver
f=json.loads((survey/'results/t1_fstar.json').read_text())['fstar_8_10'] if key=='star' else 3.
lit=h.text(fixed=h.shortest_wavelength(f)/8,layers=8,face=(2,2))
a,b=h.O[1],h.O[2]
d=(b-a)/np.linalg.norm(b-a); normal=np.array([-d[1],d[0]]); width=float((h.C[0]-a)@normal)
assert .99*gap<width<=gap
class Done(Exception):pass
actual=solver._prepare_formulation_mesh; rec={}
def capture(*args,**kw):
    mesh,_,_=actual(*args,**kw)
    lens=[]
    for e in mesh.elements:
        p,q=e.p0-a,e.p1-a
        if min(max(abs(p@normal-v),abs(q@normal-v)) for v in (0.,width))>1e-10:continue
        lo,hi=sorted([p@d,q@d])
        if min(hi,np.linalg.norm(b-a))-max(lo,0)>1e-12:lens.append(np.linalg.norm(q-p))
    rec.update(fixed_P3_solved_elements=len(mesh.elements),face_elements=len(lens),physical_min_gap_m=width,longest_facing_length_m=max(lens),max_h_over_gap=max(lens)/width)
    raise Done()
try:
    with patch.object(solver,'_prepare_formulation_mesh',capture):
        methods.ghost(lit,f,np.arange(0.,360.,2.),threads=1,factorization='dense',basis_order=3)
except Done: pass
assert rec
with np.load(survey/f'results/t1c/{key}_fine.npz') as x, np.load(survey/('results/t1/ref_star_8_12.npz' if key=='star' else 'results/t1c/'+key+'_ref_b.npz')) as ref:
    rec['archived_fine_error']={p:float(np.max(abs(x[p]-ref[p]))/np.max(abs(ref[p]))) for p in ('TE','TM')}
rec['reported_vertical_gap_mm']=gap*1e3
out=root/'results'/'held-filter';out.mkdir(exist_ok=True)
(out/(key+'.json')).write_text(json.dumps(rec,indent=2)+'\n')
print(key,rec)
