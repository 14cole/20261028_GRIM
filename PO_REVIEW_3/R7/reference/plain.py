"""Plain PO control for the same three original STL inputs."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from cuts import fixture,patch,options,np,TemporaryDirectory,time,resource,write_stl,m
for i in [52,372,1012]:
    t,_,rot,shift,meta=fixture(i)
    t=t@rot.T+shift
    if meta['binary32']:t=t.astype('f4').astype(float)
    with np.load(HERE.parent/f'cuts_{i}.npz') as z:az,el=z['az'],z['el']
    with TemporaryDirectory() as tmp:
        mesh=Path(tmp)/'control.stl'
        write_stl(mesh,t)
        start=time.perf_counter()
        with patch.object(options,'fresh_cpu_budget',return_value=1):
            response=m.estimate_body_from_mesh(mesh,units='meters',output_grim=Path(tmp)/'control.grim',
                frequencies_ghz=[1.],azimuths_deg=az,elevations_deg=el)
            with np.load(response['output']) as z:
                amp=z['rcs_complex'][:,:,0,:2]
                assert np.isfinite(amp).all() and amp.shape==(30,2,2)
        np.savez(HERE/f'plain_{i}.npz',amp=amp,elapsed_s=time.perf_counter()-start,
                 peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
