"""Fix the upstream controller settings, expose solved panels, and vary only the gap partition."""
from pathlib import Path
import argparse,os,sys,json,resource,time
from unittest.mock import patch
import numpy as np
from twin import metrics, modify, angles
root=Path(__file__).resolve().parent
survey=Path(os.environ.get('SURVEY',root.parent/'claude/audits/claude-2026-11-30/frontier-review')).resolve()
os.environ.setdefault('GRIM_ROOT',str(root.parent/'main'))
sys.path.insert(0,str(survey.parents[1]/'claude-2026-11-29/discretization-study'))
import methods
from ghost_backend.twod import solver
parse=argparse.ArgumentParser();parse.add_argument('label');parse.add_argument('--cap',type=float,default=0);parse.add_argument('--align',action='store_true')
args=parse.parse_args();dest=root/'results'/('actual-'+args.label);dest.mkdir(exist_ok=True,parents=True)
start=time.perf_counter()
literal=(root/'results'/('coarse' if args.label=='coarse' else 'fine')/'input.geo').read_text()
if args.cap or args.align:literal=modify(literal,args.align,args.cap)
(dest/'input.geo').write_text(literal)
record={};meshes=[]
original=solver._prepare_formulation_mesh
def capture(*a,**kw):
    result=original(*a,**kw);mesh,_,_=result
    coords=np.array([[e.p0,e.p1] for e in mesh.elements])
    meshes.append(coords)
    return result
with patch.object(solver,'_prepare_formulation_mesh',capture):
    r=methods.ghost(literal,5.,angles,threads=1,factorization='dense',basis_order=3)
assert meshes and all(np.array_equal(meshes[0],m) for m in meshes)
solved=meshes[0]
stage= 'properties: 2 1 0 0 0\n'+'\n'.join(' '.join('%.17g'%v for v in pair.ravel()) for pair in solved)+'\n'
record=dict(submitted=metrics(literal),solved=metrics(stage),**r['info'])
assert record['solved']['geometry_panel_count']==record['panels']
np.savez_compressed(dest/'fields.npz',TE=r['TE'],TM=r['TM'],angles=angles)
np.savez_compressed(dest/'solved-mesh.npz',endpoints=solved)
record.update(elapsed_s=time.perf_counter()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(dest/'record.json').write_text(json.dumps(record,indent=2,default=str)+'\n')
print(args.label,record['solved']['max_h_over_gap'],len(solved),flush=True)
