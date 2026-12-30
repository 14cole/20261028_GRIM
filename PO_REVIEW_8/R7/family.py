"""Out-of-family comparison. Eleven spans, conical nose. One exact angular period."""
from pathlib import Path
import sys,importlib,time,resource
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'R4'))
import os
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'))
from ghost_backend.twod.assembly.native import phase
assert Path(phase.__file__).resolve().is_relative_to(Path(os.environ['GRIM_ROOT']))
import fast
g=importlib.reload(fast.ds.geo)
import importlib.util
spec=importlib.util.spec_from_file_location("whole",ROOT/"PO_REVIEW_6/R5/direct.py")
direct=importlib.util.module_from_spec(spec)
spec.loader.exec_module(direct)
import tab_run
tab=tab_run.tab
g.AZ=np.arange(90.)
def cone(z):
    z=np.asarray(z)
    return np.where(z<=.060,.016+.008*z/.060,np.where(z<.156,.024,np.maximum(0.,.024*(.240-z)/.084)))
g.skin=cone
fast.ds.long.profile=g.profile
def trial(span):
    g.CASES['full']=(4,[(12+90*i,span,5,27,0) for i in range(4)])
    out={'span':span,'az':g.AZ,'el':g.EL}
    def record(label,fn):
        start=time.process_time(),time.perf_counter()
        r=fn()
        out[label+'_cpu']=time.process_time()-start[0]
        out[label+'_wall']=time.perf_counter()-start[1]
        out[label+'_peak']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
        return r
    for n,flip in [(2,False),(2,True),(3,False)]:
        label=f'whole{n}'+('r' if flip else '')
        r=record(label,lambda:direct.calculate('full',n,3,flip,False,False))
        out[label]=r['amp']
        out[label+'_triangles']=r['triangles']
    for n in (2,3):
        label=f'band{n}'
        r=record(label,lambda:fast.fixed.compress.run(n,3,8,all_angles=True,cap2=4))
        out[label]=r['amp']
        out[label+'_triangles']=r['triangles']
    with tab.tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'test.stl'
        tab.stl(p,g.exterior('full',3))
        for label in ('po','option'):
            meta=record(label,lambda:tab.m.estimate_body_from_mesh(p,units='meters',output_grim=p.with_suffix('.grim'),
                 frequencies_ghz=[3.],azimuths_deg=g.AZ,elevations_deg=g.EL,round_body=label=='option'))
            with np.load(meta['output']) as q:out[label]=q['rcs_complex'][:,:,0,:2]
    np.savez_compressed(HERE/f'span_{span}.npz',**out)
    print('done',span,sum(v for k,v in out.items() if k.endswith('_cpu')),flush=True)
if __name__=='__main__':trial(int(sys.argv[2]))
