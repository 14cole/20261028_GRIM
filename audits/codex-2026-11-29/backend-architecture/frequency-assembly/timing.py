"""Fresh public solves with either normal assembly or nine within-sweep matrix anchors.

Independent original-matrix verification is performed by operator_bank.py, outside
these timings. A trial's internal quality checks apply to the matrix it receives.
"""
from pathlib import Path
import argparse, json, resource, sys, time
from math import comb
from unittest.mock import patch
import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("tree",type=Path)
parser.add_argument("case",choices=("quarter","narrow","wide"))
parser.add_argument("mode",choices=("base","bank"))
parser.add_argument("output",type=Path)
args=parser.parse_args()
here=Path(__file__).resolve().parent
args.output.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(args.tree.resolve()/"tools/GHOST"))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import dielectric

fs=np.linspace(2.,{"quarter":2.25,"narrow":2.5}.get(args.case,4.),17)
angles=np.arange(-90,90)
anchors=np.arange(0,17,2)
options=dict(mesh_strategy="global",basis_order=1,assembly_threads=1,blas_threads=1,
             factorization="dense",rhs_compression="off",angle_batch_size=256)
bank={"TE":{},"TM":{}};fields={};events=[]
original=dielectric.assemble_system
def assemble(mesh,infos,pol,k0,*orders,**kwargs):
    tick=time.perf_counter()
    if args.mode=="base" or fi%2==0:
        a=original(mesh,infos,pol,k0,*orders,**kwargs)
        if args.mode=="bank": bank[pol][fi]=a.copy(order="F")
    else:
        w=np.array([(-1)**i*comb(8,i) for i in range(9)],float)/(fi-anchors)
        w/=w.sum()
        a=w[0]*bank[pol][0]
        for v,i in zip(w[1:],anchors[1:]):
            a+=v*bank[pol][int(i)]
    events.append(time.perf_counter()-tick)
    return a

start=time.perf_counter()
geo=build_geometry_snapshot(*parse_geometry((here/"verified"/args.case/"fixture.geo").read_text()))
with patch.object(dielectric,"assemble_system",assemble),cpu_allocation_scope(1):
    for fi in [*anchors,*range(1,17,2)]:
        result=solver.solve_monostatic_rcs_2d(geo,[float(fs[fi])],angles.tolist(),geometry_units="meters",
                                              strict_quality_gate=True,execution_options=options)
        assert result["metadata"]["quality_gate"]["passed"]
        for ch in ("HH","VV"):
            data=result["co_solved_samples"][ch]
            fields[f"{fi}_{ch}"]=np.array([complex(r["rcs_amp_real"],r["rcs_amp_imag"]) for r in data])
elapsed=time.perf_counter()-start
np.savez_compressed(args.output/"fields.npz",**fields)
report=dict(case=args.case,mode=args.mode,elapsed=elapsed,assembly=sum(events),n_assembly_calls=len(events),
            peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
            bank_bytes=sum(a.nbytes for channel in bank.values() for a in channel.values()))
(args.output/"times.json").write_text(json.dumps(report,indent=2)+"\n")
print(report,flush=True)
