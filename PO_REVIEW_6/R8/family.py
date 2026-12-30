"""Eleven tip positions at constant span and chord. Relative changes in mm."""
from pathlib import Path
import sys,time,resource
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R5'))
import vehicle as g
def setup(j):
    g.CASES['series']=(4,[(p,h,a+j,b+j,m) for p,h,a,b,m in g.CASES['quad'][1]])
    return 'series'
if __name__=='__main__':
    import direct
    import tab_run
    tab=tab_run.tab
    for j in map(int,sys.argv[2:]):
        key=setup(j)
        out={}
        for n,flip in [(2,False),(2,True),(3,False)]:
            z=direct.calculate(key,n,3,flip,False,False)
            tag=str(n)+('_flip' if flip else '')
            for name in ('amp','cpu_s','wall_s','peak_MiB','triangles','unknowns'):
                out[name+tag]=z[name]
        with tab.tempfile.TemporaryDirectory() as temp:
            src=Path(temp)/'body.stl'
            tab.stl(src,g.exterior(key,3))
            for name in ('po','option'):
                w,c=time.perf_counter(),time.process_time()
                meta=tab.m.estimate_body_from_mesh(src,units='meters',output_grim=src.with_suffix('.grim'),
                        frequencies_ghz=[3.],azimuths_deg=g.AZ,elevations_deg=g.EL,round_body=name=='option')
                out[name+'_cpu']=time.process_time()-c
                out[name+'_wall']=time.perf_counter()-w
                with np.load(meta['output']) as q:out[name]=q['rcs_complex'][:,:,0,:2]
        out['peak_MiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
        np.savez_compressed(HERE/f'variant_{j}.npz',**out)
