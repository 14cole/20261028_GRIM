"""Match the projection mesh's realized P2/P3 size with ordinary uniform edge spacing."""
from pathlib import Path
import sys,time,json
import numpy as np
from generate import loops,redistribute,partition
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.options import efficient_defaults,cpu_allocation_scope
from ghost_backend.twod import solver

class StopMesh(BaseException):pass

def actual(text):
    original=solver._build_panels; captured=[]
    def measured(*a,**kw):
        panels=original(*a,**kw); captured.extend(panels);raise StopMesh
    solver._build_panels=measured
    try:
        with cpu_allocation_scope(1):
            solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=build_geometry_snapshot(*parse_geometry(text)),frequencies_ghz=[4.4],elevations_deg=list(range(0,360,2)),geometry_units='meters',execution_options=dict(efficient_defaults(),research_small_job_p3=True,assembly_threads=1,blas_threads=1),mesh_convergence_policy=dict(complex_max_limit=1e-4,complex_rms_limit=5e-5,max_abs_limit_db=.01,rms_limit_db=.002,phase_max_limit_deg=.1,phase_rms_limit_deg=.02,fine_factor=1.5))
    except StopMesh:pass
    finally:solver._build_panels=original
    assert captured
    return len(captured)

def main():
    t=time.perf_counter(); source=(root/'inputs/plain.geo').read_text(); domain=loops(source)
    target=actual((root/'inputs/auto_4.4.geo').read_text()); assert target==270
    edges={(i,j):np.linalg.norm(b-a) for i,body in enumerate(domain) for j,(a,b) in enumerate(body)}
    lengths=np.array(list(edges.values())); first=target-30; history=[];best=None
    for total in [first]+[x for step in range(1,75) for x in [first+step,first-step]]:
        raw=total*lengths/sum(lengths); counts=np.floor(raw).astype(int);counts[np.argsort(-(raw-counts),kind='stable')[:total-sum(counts)]]+=1
        cuts={key:np.linspace(0,1,n+1) for key,n in zip(edges,counts)};text=redistribute(domain,cuts,'uniform');partition(domain,loops(text));n=actual(text);row=dict(submitted=total,built=n,per_side=counts.tolist());history.append(row)
        if best is None or abs(n-target)<abs(best[0]-target):best=(n,text,row)
        if n==target:break
    (root/'inputs/matched_4.4.geo').write_text(best[1]);(root/'match.json').write_text(json.dumps(dict(target=target,chosen=best[2],mesh_only_wall_s=time.perf_counter()-t,candidates=history),indent=1)+'\n');print(target,best[2],flush=True)
if __name__=='__main__':main()
