"""Project the four current spaces. Cache the unprojected sector blocks for the lower-resolution tests."""
from pathlib import Path
import resource,sys,time
import numpy as np
from scipy.sparse import save_npz
HERE=Path(__file__).resolve().parent

def evaluate(t,ed,N,U,split,bands,drives,fixed,root,xyz,log):
    import flux
    work=Path(sys.argv[1])
    # Match Round 16 R1's sector store. No shared drive or shell is
    # changed when the field is solved in each of the four subspaces.
    cpu,wall=time.process_time(),time.perf_counter()
    flux.spaces=lambda fine:['T','L','G','F']
    fields=flux.standard_solve(t,ed,N,U,split,bands,drives,fixed,root,xyz,log)
    fields.update(proj_cpu_s=time.process_time()-cpu,proj_wall_s=time.perf_counter()-wall)
    cpu,wall=time.process_time(),time.perf_counter()
    for j in range(4):
        save_npz(work/f'U{j}.npz',U[j])
        np.save(work/f'Z{j}.npy',bands[j])
    np.savez_compressed(work/'indices.npz',ed=ed,N=N,mask=split.mask,
                        drives=np.array(drives),fixed=fixed,root=root)
    fields.update(store_cpu_s=time.process_time()-cpu,store_wall_s=time.perf_counter()-wall)
    return fields

def finalize(work):
    # Strip out the four projection solves for the control using all
    # lower-resolution bases. Keep job peak RSS inclusive of both passes.
    with np.load(HERE/'A_S.npz') as z,np.load(work/'indices.npz') as y:
        d=dict(y)
        d.update({k:z[k] for k in ['points','sides','ratio','root_xyz','audit','body_cond',
                   'assembly','projected_error','peak_MiB','window_check']})
        for field in ('cpu_s','wall_s'):
            d[field]=z[field]-z['proj_'+field]
        assert d['cpu_s']>d['assembly']>0
    np.savez_compressed(work/'operator.npz',**d)
if __name__=='__main__':finalize(Path(sys.argv[1]))
