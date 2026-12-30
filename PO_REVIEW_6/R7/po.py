"""Full body, default bounces, identical VV/HH cuts for each tab setting."""
import sys,time,resource
from pathlib import Path
import numpy as np
import long
long.configure()
from tab_run import tab
g=long.g
def run(n,method):
    tri=g.exterior('full',n)
    np.testing.assert_allclose(np.ptp(tri[:,:,2]),2.4384,rtol=0,atol=1e-10)
    assert np.all(np.linalg.norm(tri[~g._fins,:,:2],axis=-1)<=.1016+1e-10)
    with tab.tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'large.stl'
        tab.stl(p,tri)
        w,c=time.perf_counter(),time.process_time()
        meta=tab.m.estimate_body_from_mesh(p,units='meters',output_grim=p.with_suffix('.grim'),round_body=method=='option',
             frequencies_ghz=[3.,5.,10.],azimuths_deg=g.AZ,elevations_deg=g.EL)
        with np.load(meta['output']) as q:amp=q['rcs_complex'][...,:2]
        print(n,method,len(tri),meta['warnings'],time.process_time()-c,flush=True)
        np.savez_compressed(long.HERE/f'{method}_{n}.npz',amp=amp,triangles=len(tri),cpu_s=time.process_time()-c,
                    wall_s=time.perf_counter()-w,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,warnings=str(meta['warnings']))
if __name__=='__main__':run(int(sys.argv[1]),sys.argv[2])
