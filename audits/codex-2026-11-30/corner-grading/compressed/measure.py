"""One isolated production solve. Fields, full native metadata and kernel strategy are archived."""
from pathlib import Path
import os,resource,time,json,sys,hashlib,argparse
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('repo',type=Path);p.add_argument('fixture');p.add_argument('route',choices=['dense','compressed']);p.add_argument('order',type=int);p.add_argument('rep',type=int)
p.add_argument('--diagnose',action='store_true')
a=p.parse_args()
root=Path(__file__).resolve().parent
sys.path.insert(0,str(a.repo.resolve()/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.compressed import hmatrix
out=root/'raw'/f'{a.fixture}-{a.route}-p{a.order}-{a.rep}'
out.mkdir(parents=True,exist_ok=False)
angles=np.arange(0,360,2,dtype=float)
opts=dict(factorization=a.route,basis_order=a.order,mesh_strategy='global',assembly_threads=1,blas_threads=1,rhs_compression='auto',angle_batch_size=180)
trees=[]
if a.diagnose:
    original=hmatrix.ClusterTree.partition
    def inspect(self,eta):
        far,near=original(self,eta)
        def describe(adjacency):
            tiles=[];areas=[]
            for row,partners in adjacency.items():
                for col in partners:
                    sa=int(self.stop[row]-self.start[row]);sb=int(self.stop[col]-self.start[col])
                    tiles.append((row,int(col)));areas.append(sa*sb)
            return dict(count=len(tiles),entries=sum(areas),largest=max(areas,default=0))
        trees.append(dict(eta=eta,far=describe(far),near=describe(near)))
        return far,near
    hmatrix.ClusterTree.partition=inspect
t=time.perf_counter()
cpu_start=time.process_time()
src=root/'fixtures'/(a.fixture+'.geo')
info=dict(fixture=a.fixture,route=a.route,order=a.order,rep=a.rep,diagnostic=a.diagnose,options=opts)
try:
    text=src.read_text();snap=build_geometry_snapshot(*parse_geometry(text))
    with compact_samples(),cpu_allocation_scope(1):
        result=solve_monostatic_rcs_2d(snap,[4.],angles.tolist(),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,execution_options=opts)
    m=result['metadata']
    dest=out/'fields.grim'
    export_solver_result(result,str(dest),source_path=src.name)
    info.update(seconds=time.perf_counter()-t,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,success=m['quality_gate']['passed'],
                n=m['dense_largest_system'],panels=m['panel_count'],meta=m)
    with np.load(dest) as f:
        assert np.array_equal(f['azimuths'],angles)
        assert set(f['polarizations'])=={'VV','HH'}
        assert np.isfinite(f['rcs_complex']).all()
except Exception as exc:
    import traceback
    info.update(success=False,seconds=time.perf_counter()-t,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,msg=str(exc),traceback=traceback.format_exc())
info.update(cpu_seconds=time.process_time()-cpu_start,sha256=hashlib.sha256(src.read_bytes()).hexdigest(),trees=trees,affinity=sorted(os.sched_getaffinity(0)),libs=sorted({v.split('/')[-1] for v in open('/proc/self/maps').read().splitlines() if 'libghost' in v}))
(out/'record.json').write_text(json.dumps(info,indent=1,default=lambda v:v.tolist() if isinstance(v,np.ndarray) else v.item() if isinstance(v,np.generic) else str(v))+'\n')
print(out.name,info['success'],round(info['seconds'],2),round(info['rss_mib'],1),info.get('panels'),info.get('n'),info.get('msg',''),flush=True)
