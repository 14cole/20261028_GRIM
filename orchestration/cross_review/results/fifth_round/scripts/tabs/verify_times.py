"""verify_times.py CHECKOUT: Verify candidates for absorbers with 6, 9 and 12 tolerances, as built, climbing at every frequency and angle on every level, or at every one on the first level and from there on also from the last level's place: worst reflection by level, and seconds. Band 2 to 18 GHz"""
import sys, time, numpy as np, math
sys.path[:0]=[sys.argv[1]+'/tools/FREDDY',sys.argv[1]]
import ibc.robust_design as R
from ibc.compute import LayerConfig, UncertaintyConfig
OFF=UncertaintyConfig(False,0.,0.,0.); PEAKS=R.peaks
def cfg(kind,*v,tol=()):
    t={k:dict(bound=b,units='%',distribution='Uniform',group='',loading=0.) for k,b in tol}
    return LayerConfig(0.,False,'','',0.,is_sheet=True,sheet_resistance=v[0],inv_rs_min=v[0],inv_rs_max=v[0],inv_rs_accuracy=1.,tolerances=t) if kind=='sheet' else LayerConfig(v[0],False,'','',0.,material_source='constant',inv_t_min_in=v[0],inv_t_max_in=v[0],inv_t_accuracy_in=.01,constant_eps_real=v[1],constant_eps_imag=v[2],constant_mu_real=1.,constant_mu_imag=0.,tolerances=t)
from ibc.design_search import InverseSearchRequest, run_inverse_search
from ibc.inverse_grid import DesignGrid
from ibc.ui_options import INVERSE_SCORE_ROBUST
full=(('thickness',5.),('eps_real',5.),('eps_imag',10.)); two=full[:2]
stacks={6:[cfg('sheet',400.,tol=(('sheet_resistance',10.),)),cfg('slab',.15,1.1,-.002,tol=two),cfg('sheet',250.,tol=(('sheet_resistance',10.),)),cfg('slab',.15,1.1,-.002,tol=two)],
 9:[cfg('sheet',900.,tol=(('sheet_resistance',10.),)),cfg('slab',.13,1.1,-.002,tol=two),cfg('sheet',450.,tol=(('sheet_resistance',10.),)),cfg('slab',.13,1.1,-.002,tol=two),cfg('sheet',250.,tol=(('sheet_resistance',10.),)),cfg('slab',.13,1.1,-.002,tol=two)],
 12:[cfg('sheet',900.,tol=(('sheet_resistance',10.),)),cfg('slab',.13,1.1,-.02,tol=full),cfg('sheet',450.,tol=(('sheet_resistance',10.),)),cfg('slab',.13,1.1,-.02,tol=full),cfg('sheet',250.,tol=(('sheet_resistance',10.),)),cfg('slab',.13,1.1,-.02,tol=full)]}
f=np.linspace(2,18,int(sys.argv[2]) if len(sys.argv)>2 else 33).tolist(); angles=[0.,15.,30.]
for n,stack in stacks.items():
    (c,_m,_f,_s),_=run_inverse_search(InverseSearchRequest(stack,f,angles,'tm',OFF,INVERSE_SCORE_ROBUST,None,DesignGrid(stack),1,'t',0.,0.,-10.,None),stop_requested=lambda: False,progress=lambda *_: None); print(f'{n} tolerances, {len(f)} frequencies, {len(angles)} angles: Inverse Design worst {c[0].score_db:.3f} dB',flush=True)
    for name,every in (('as built',lambda level: False),('every point',lambda level: True),('every point on the first level',lambda level: level==0)):
        level=[0]
        def peaks(grid,every=every): return np.arange(grid.size) if every(level[0]) else PEAKS(grid)
        R.peaks=peaks; t=time.time()
        def step(ci,total,text):
            if 'refinement' in text: level[0]=int(text.split('refinement ')[1].split('/')[0])+1
        try: v=R.verify_candidates(stack,c,f,angles,'tm',OFF,-10.,None,progress=step)['candidates'][0]; print(f'   {name:32s} worst by level',' '.join(f"{h['worst_reflection_db']:.3f}" for h in v['refinement_history']),f'{time.time()-t:.1f} s',flush=True)
        except ValueError as error: print('  ',name,error)
