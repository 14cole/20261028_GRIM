"""One stack on five pages: Impedance, Off Angle at 0 deg, Inverse Design (one design), Verify candidate, own global search. argv seed seconds"""
import sys, time, numpy as np
from unittest.mock import patch
from ibc.compute import *
from ibc.uncertainty import impedance_envelope
from ibc.ui import ImpedanceGui
from ibc.design_search import InverseSearchRequest, run_inverse_search
from ibc.inverse_grid import DesignGrid
from ibc.robust_design import load_design, verify_candidates
from ibc.ui_options import INVERSE_SCORE_WHOLE_BAND
from f_shared import brute
rng=np.random.default_rng(int(sys.argv[1])); end=time.time()+float(sys.argv[2]); gui=ImpedanceGui.__new__(ImpedanceGui)
def L(i,e,m): return LayerConfig(i,False,'','',0.,material_source='constant',inv_t_min_in=i,inv_t_max_in=i,inv_t_accuracy_in=.01,constant_eps_real=e.real,constant_eps_imag=e.imag,constant_mu_real=m.real,constant_mu_imag=m.imag)
def S(r): return LayerConfig(0.,False,'','',0.,is_sheet=True,sheet_resistance=r,inv_rs_min=r,inv_rs_max=r,inv_rs_accuracy=1.)
rows=[]; n=0
while time.time()<end:
    cfgs=[]; stack=[]
    for i in range(rng.integers(1,4)):
        if rng.random()<.6: r=round(float(np.exp(rng.uniform(np.log(100),np.log(1500)))),1); cfgs.append(S(r)); stack.append(('sheet',r))
        e=round(float(np.exp(rng.uniform(0,np.log(12)))),3); tan=rng.choice([0,.002,.05,.4]); m=float(rng.choice([1,1,2])); mi=float(rng.choice([0,.4])) if m>1 else 0.; t=round(float(rng.uniform(.03,.35)),4)
        eps=complex(e,-round(e*tan,5)); mu=complex(m,-mi); cfgs.append(L(t,eps,mu)); stack.append((t*.0254,eps,mu))
    pct=[float(rng.choice([0,2,5,10,20])) for _ in range(3)]
    if sum(p>0 for p in pct)<1: continue
    cfg=UncertaintyConfig(True,*pct); f=[float(x) for x in np.round(np.linspace(6,14,5)+rng.uniform(-.5,.5),4)]; layers=load_design(cfgs); half=np.array(pct)/100
    imp=np.array(impedance_envelope(f,layers,'pec',cfg)['reflection_bounds'][1])
    with patch.object(ImpedanceGui,'_summarize_angle_run',return_value=''): _o,lo,hi,_s=gui._compute_angle_mode(layers,cfg,[0.,40.],f,'te')
    off=np.asarray(hi['metal_loss_db'])[:,0]
    req=InverseSearchRequest(cfgs,f,[0.],'te',cfg,INVERSE_SCORE_WHOLE_BAND,None,DesignGrid(cfgs),1,'t',0.,0.,-10.,None)
    (c,msg,_f,smp),done=run_inverse_search(req,stop_requested=lambda:False,progress=lambda *_:None)
    inv=done['worst_reflection'][0][:,0]
    ver=verify_candidates(cfgs,c,f,[0.],'te',cfg,-10.,dict(samples=64,seed=3,repeats=2,levels=1),continuous=False)['candidates'][0]
    b=np.array([brute(stack,x,0.,'te','metal_loss_db',half) for x in f])
    n+=1
    rows.append((np.abs(imp-off).max(),np.abs(imp-inv).max(),abs(-10-ver['worst_margin_db']-b.max()),(b-imp).max(),(b-off).max(),abs(c[0].score_db-10-inv.max()+20) if False else abs((c[0].score_db-10)-inv.max()),str(stack)[:200],pct))
r=np.array([x[:6] for x in rows]); print('stacks',n,'largest difference: impedance-offangle %.3f  impedance-inverse %.3f  verify-own %.3f  own-impedance %.3f  own-offangle %.3f  score-curve %.3f'%tuple(r.max(axis=0)))
for x in sorted(rows,key=lambda x:-max(x[:6]))[:4]: print(np.round(x[:6],3),x[6],x[7])
