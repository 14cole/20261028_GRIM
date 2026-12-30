"""BoR calls to a separate GHOST export. Positive n=1 on each arc chord."""
import sys,time,os,resource
from geometry import *
ROOT=Path(os.environ['GHOST_ROOT']).resolve()/'tools/GHOST'
sys.path.insert(0,str(ROOT))
from ghost_backend.bor import dispatch
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
assert Path(dispatch.__file__).resolve().is_relative_to(ROOT)

def solve(snapshot,f):
    t=time.process_time(); w=time.perf_counter()
    a=dispatch.solve_monostatic_rcs_bor(snapshot,[float(f)],THETA.tolist(),geometry_units='meters',workers=1)
    amp=np.array([[v['rcs_amp_real']+1j*v['rcs_amp_imag'] for v in a['co_solved_samples'][p]]
                  for p in ('VV','HH')]).T
    meta=a['metadata']['per_frequency'][0]
    return dict(amp=amp,panels=meta['mesh_elements_total'],order=meta['mode_cap'],cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
if __name__=='__main__':
    for n in map(int,sys.argv[1:]):
        for name,s in STACKS.items():
            snapshot=build_geometry_snapshot(*parse_geometry(layer_text(s,n)))
            for f in FS:
                z=solve(snapshot,f)
                print(n,name,f,z['cpu_s'],z['peak_MiB'],db(z['amp']).min(),db(z['amp']).max(),flush=True)
                np.savez_compressed(HERE/f'sphere_{name}_{n}_{f}.npz',**z)
