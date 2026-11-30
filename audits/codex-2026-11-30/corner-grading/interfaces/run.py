"""One public strict fixed-mesh GHOST solve in a new process."""
from pathlib import Path
import argparse, json, sys, time, resource, traceback
import numpy as np
from fixture import make

p=argparse.ArgumentParser()
p.add_argument("checkout",type=Path);p.add_argument("scene");p.add_argument("count",type=int);p.add_argument("ratio",type=float)
p.add_argument("order",type=int);p.add_argument("backend",choices=["dense","compressed"]);p.add_argument("rep",type=int)
p.add_argument("--ghz",type=float,default=3.)
p.add_argument("--diagnostic",action="store_true",help="Save a failed geometry diagnostic without accepting its result")
args=p.parse_args()
here=Path(__file__).resolve().parent
sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

scene,n,r,p=args.scene,args.count,args.ratio,args.order
fixture,mn,mx=make(scene,n,r)
short=f"{scene}-n{n}-r{r:.2f}"
key=f"{short}-p{p}-{args.backend}-{args.rep}"
geo=here/"geometries"/(short+".geo")
out=here/("results" if args.ghz==3. else f"results_{args.ghz:g}ghz")
geo.parent.mkdir(exist_ok=True);out.mkdir(exist_ok=True)
if geo.exists():assert geo.read_text()==fixture
else:geo.write_text(fixture)
opts=dict(factorization=args.backend,basis_order=p,mesh_strategy="global",assembly_threads=1,blas_threads=1,
          rhs_compression="auto",angle_batch_size=256)
if args.diagnostic:
    out=here/"failed_gate_diagnostic";out.mkdir(exist_ok=True)
angle=np.arange(0,360,2)
row=dict(scene=scene,frequency_ghz=args.ghz,count=n,ratio=r,order=p,backend=args.backend,rep=args.rep,min_length=mn,max_length=mx,opts=opts)
start=time.perf_counter()
try:
    snap=build_geometry_snapshot(*parse_geometry(geo.read_text()))
    with cpu_allocation_scope(1):
        res=solve_monostatic_rcs_2d(snap,[args.ghz],angle.tolist(),geometry_units="meters",strict_quality_gate=not args.diagnostic,compute_condition_number=True,execution_options=opts)
    meta=res["metadata"];row["passed"]=meta["quality_gate"]["passed"]
    row["panels"]=meta["panel_count"];row["unknowns"]=meta["dense_largest_system"]
    arrays=dict(angles=angle)
    for pol,ch in (("TE","VV"),("TM","HH")):
        data=res["co_solved_samples"][ch]
        vals=np.array([[v['theta_scat_deg'],v['rcs_amp_real'],v['rcs_amp_imag'],v['linear_residual']] for v in data])
        assert np.array_equal(vals[:,0],angle) and np.isfinite(vals).all()
        arrays[pol]=vals[:,1]+1j*vals[:,2];arrays[pol+'_residual']=vals[:,3]
    np.savez_compressed(out/(key+".npz"),**arrays)
    row['metadata']=meta
except Exception as exc:
    row.update(passed=False,error=str(exc),traceback=traceback.format_exc())
row["wall"]=time.perf_counter()-start;row["rss"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
def enc(v):
    if isinstance(v,np.ndarray): return v.tolist()
    if isinstance(v,np.generic):return v.item()
    return str(v)
(out/(key+".json")).write_text(json.dumps(row,default=enc,separators=(',',':'))+'\n')
print(key,row['passed'],round(row['wall'],3),round(row['rss']),row.get("panels"),row.get("error","")[:200],flush=True)
