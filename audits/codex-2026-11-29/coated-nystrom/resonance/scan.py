"""Real-frequency, exact-domain controls for the direct trace research solver."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from scipy.linalg import svdvals

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"nystrom"))
import coated

def rectangle(w,h,center):
    return np.array([[-w/2,-h/2],[w/2,-h/2],[w/2,h/2],[-w/2,h/2]])+center

core_width=.05
outer_w,outer_h=.103,.088
core_center=np.array([-.004,.002])
outer_center=np.array([.003,-.001])
core=rectangle(core_width,core_width,core_center)
outer=rectangle(outer_w,outer_h,outer_center)
angles=np.arange(0,360,2.)
def mode_frequency(which, eps):
    if which=="core":
        return coated.C0*np.sqrt(2.)/(2*core_width*np.sqrt(np.real(eps)))*1e-9
    if which=="outer":
        return coated.C0/2*np.hypot(1/outer_w,1/outer_h)*1e-9
    raise ValueError(which)

def analytical_core_trace(c, pol):
    # Separated (m,n)=(1,1) interior square mode, dimensionless shape.
    rel=(c.z-core_center)/core_width+.5
    x,y=rel.T*np.pi
    if pol=="TM":
        grad=np.stack([np.cos(x)*np.sin(y),np.sin(x)*np.cos(y)],axis=1)
        return (c.normal*grad).sum(axis=1)
    return np.cos(x)*np.cos(y)

def solve_case(which,eps,ratio,depth,p,out):
    f0=mode_frequency(which,eps)
    f=f0*ratio
    modes={}
    c=coated.make_mesh(core,p,depth)
    original=coated._system
    def inspect(blocks,pol,beta):
        A=original(blocks,pol,beta)
        # Called twice when held-out equations are requested. The first is
        # the actual matrix factored by solve. Save its diagnostics only.
        if pol not in modes:
            s=svdvals(A,check_finite=False)
            trial=np.r_[np.zeros(len(A)-len(c.z)),analytical_core_trace(c,pol)]
            floor=np.finfo(float).eps*len(A)
            modes[pol]=dict(sigma_min=float(s[-1]),sigma_max=float(s[0]),
                            sv_ratio=float(s[-1]/s[0]),
                            numerical_rank=int(np.count_nonzero(s>s[0]*floor)),rank_threshold_relative=float(floor),
                            core_mode_scaled_residual=float(np.linalg.norm(A@trial)/np.linalg.norm(trial)/s[0]))
        return A
    with patch.object(coated,"_system",inspect):
        r=coated.solve(outer,core,f,eps,1.,angles,order=p,depth=depth,near_order=32,
                       heldout=True,return_traces=True)
    selected=np.arange(0,len(angles),45)
    fields={"angles_deg":angles,"trace_angles_deg":angles[selected]}
    for pol,x in r['fields'].items():
        fields[pol]=x
        modes[pol].update(r['diagnostics'][pol])
        t=r["trace_data"][pol]
        core_trace=t["dn_core"]/(f*1e9*2*np.pi/coated.C0) if pol=="TM" else t["u_core"]
        # Suppress a misleading max that is dominated by a single corner
        # sample: also store the arc-length weighted L2 RMS by angle.
        trace_rms=np.sqrt(np.average(abs(core_trace)**2,axis=0,weights=c.weights))
        modes[pol]['worst_core_trace_RMS']=float(np.max(trace_rms))
        fields[pol+"_core_RMS"]=trace_rms
        fields[pol+"_core_selected"]=core_trace[:,selected]
    case=dict(mode=which,epsilon=[float(np.real(eps)),float(np.imag(eps))],mu=[1.,0.],
              ratio=ratio,ghz=f,eigen_ghz=f0,order=p,depth=depth,diagnostics=modes)
    key=f"{which}_e{args.material}_r{ratio:g}_d{depth}_p{p}"
    np.savez_compressed(out/(key+".npz"),**fields)
    (out/(key+".json")).write_text(json.dumps(case,indent=2)+"\n")
    print(key,{pol:(round(v["condition_estimate"],1),float(f"{v['core_mode_scaled_residual']:.3g}")) for pol,v in modes.items()},flush=True)

if __name__=="__main__":
    pp=argparse.ArgumentParser(description=__doc__)
    pp.add_argument("material",choices=["vacuum","lossless","lossy"])
    pp.add_argument("mode",choices=["core","outer"])
    pp.add_argument("depth",type=int)
    pp.add_argument("--order",default=5,type=int)
    pp.add_argument("--ratios",nargs="+",type=float,default=[.98,1.,1.02])
    args=pp.parse_args()
    eps={"vacuum":1.,"lossless":2.25,"lossy":2.25-.0225j}[args.material]
    out=here/"results";out.mkdir(exist_ok=True)
    for ratio in args.ratios:
        solve_case(args.mode,eps,ratio,args.depth,args.order,out)
