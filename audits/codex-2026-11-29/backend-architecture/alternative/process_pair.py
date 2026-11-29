"""Time equal error-band scalar runs in clean processes against independent references."""
import argparse
import json
import resource
import sys
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from panelized import panel_operators
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout",type=Path)
p.add_argument("case",choices=["polygon","slot"])
p.add_argument("method",choices=["GHOST","Nystrom"])
p.add_argument("--output",type=Path,default=Path(__file__).resolve().parent)
args=p.parse_args()
sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import solver
from ghost_backend.execution.options import cpu_allocation_scope,execution_scope
out=args.output
slot=args.case=="slot"
geometry=out/("slot_p8.geo" if slot else "polygon_p2.geo")
angles=np.arange(360)
k=2*np.pi*4e9/299792458
st=perf_counter()
snap=build_geometry_snapshot(*parse_geometry(geometry.read_text()))
system_details={}
if args.method=="GHOST":
    def timed(fun):
        def wrapped(*a,**kw):
            start=perf_counter();r=fun(*a,**kw);system_details["numeric_s"]=perf_counter()-start
            return r
        return wrapped
    opts=dict(mesh_strategy="global",basis_order=1,assembly_threads=1,blas_threads=1,
              factorization="dense",rhs_compression="off",angle_batch_size=128)
    with cpu_allocation_scope(1),execution_scope(opts),patch.object(solver,'_solve_multi_region_indirect',timed(solver._solve_multi_region_indirect)):
        res=solver.solve_monostatic_rcs_2d_single_polarization(snap,[4.],angles.tolist(),"TM",
                   geometry_units="meters",compute_condition_number=True,strict_quality_gate=True)
    assert res["metadata"]["quality_gate"]["passed"]
    b=np.array([complex(s["rcs_amp_real"],s["rcs_amp_imag"]) for s in res["samples"]])
    system_details["panels"]=res["metadata"]["panel_count"]
    system_details["residual"]=max(float(s["linear_residual"]) for s in res["samples"])
else:
    seg=snap["segments"][0]
    assert len(snap["segments"])==1 and int(seg["seg_type"])==2
    pairs=seg["point_pairs"]
    start=np.array([[s["x1"],s["y1"]] for s in pairs])
    stop=np.array([[s["x2"],s["y2"]] for s in pairs])
    assert np.array_equal(np.roll(start,-1,axis=0),stop)
    vertices=start[::-1]
    area2=np.sum(vertices[:,0]*np.roll(vertices[:,1],-1)-vertices[:,1]*np.roll(vertices[:,0],-1))
    assert area2>0
    start=perf_counter()
    order=6 if slot else 4;depth=2 if slot else 0
    A,z,w,no=panel_operators(vertices,k,order,depth)
    fac=lu_factor(A)
    cond,info=zgecon(fac[0],np.linalg.norm(A,1))
    assert info==0
    b=np.empty(len(angles),complex)
    residual=0.
    for j in range(0,len(angles),128):
        sl=slice(j,j+128);t=np.deg2rad(angles[sl])
        d=np.array([np.cos(t),np.sin(t)])
        inc=np.exp(1j*k*z@d)
        sol=lu_solve(fac,-inc)
        b[sl]=np.sum(-w[:,None]*inc*1j*k*(no@d+1)*sol,axis=0)
        residual=max(residual,float(np.max(np.linalg.norm(A@sol+inc,axis=0)/np.linalg.norm(inc,axis=0))))
    system_details.update(numeric_s=perf_counter()-start,nodes=len(z),condition_estimate=float(1/cond),residual=residual)
wall=perf_counter()-st
peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
if slot:
    reference=np.load(out/"sharp_fields.npz")["ghost_128"]
else:
    reference=np.load(out/"fields.npz")["polygon_ghost_sub32"]
libs=sorted({Path(line.split()[-1]).name for line in open("/proc/self/maps") if "libghost" in line})
print(json.dumps(dict(case=args.case,method=args.method,file_to_field_s=wall,peak_mib=peak,
                      peak_normalized_error=float(np.max(abs(b-reference))/max(abs(reference))),
                      mapped_ghost_libs=libs,**system_details)))
