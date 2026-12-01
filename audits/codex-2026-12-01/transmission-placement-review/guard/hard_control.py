"""A disjoint nearly overlapping pair whose projected endpoint requires real outer refinement."""
import json,sys
from pathlib import Path
import numpy as np
import mpmath as mp
from blocks import make_z,evaluate
from reference import geometric
mp.mp.dps=80

def test(h,method,depth=24):
    L=.001;left=-.346591*L;right=.489321*L
    src=np.array([[0.,0.],[L,0.]])
    obs=np.array([[left,h],[right,h]])
    z=make_z(obs,src,1e-6,True)
    try:
        out=evaluate(method,z,depth)
        return dict(completed=True,K00=out[1,0,0].real)
    except FloatingPointError as exc:
        tb=exc.__traceback__
        while tb.tb_next:tb=tb.tb_next
        d=tb.tb_frame.f_locals;i=int(d['i'])
        a,b=map(mp.mpf,[float(d['a'][i]),float(d['b'][i])]);h,L,left,right=map(mp.mpf,map(float,[h,L,left,right]))
        def J(t):
            return t*mp.atan(t/h)-h*mp.log(t*t+h*h)/2
        def antiderivative(t):
            return J(t)-J(t-L)
        true=-(antiderivative(left+b*(right-left))-antiderivative(left+a*(right-left)))/(2*mp.pi)
        got=d['fine'][1][i,0,0].real
        return dict(completed=False,err=str(exc),depth=int(d['depth']),a=float(a),b=float(b),selected_ratio=float(d['error'][i]),
                    exact_electrostatic_K00=float(true),computed_K00=float(got),abs_error=float(abs(true-got)),normalized_K00=float(abs((true-got)/true)))

ans={}
for method in ['stock','compensated']:
    ans[method]={}
    for h in [4.11e-7,4.11e-12,4.11e-14,4.11e-15]:
        ans[method][str(h)]=test(h,method)
        print(method,h,ans[method][str(h)],flush=True)
dest=Path('results/hard-control.json');dest.write_text(json.dumps(ans,indent=2)+'\n')
