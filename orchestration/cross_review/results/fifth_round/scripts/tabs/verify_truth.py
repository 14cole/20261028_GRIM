"""verify_truth.py CHECKOUT: is the worst reflection that Inverse Design reports for the two designs really reached inside the tolerances? My own field solver (every interface condition at once) at the place that the search found, and the two pages' answers"""
import os, sys, time, itertools
here=os.path.dirname(os.path.abspath(__file__))
tree=sys.argv[1]; src=open(os.path.join(here,*'../../../../../reviews/UPD-221/worst_random.py'.split('/'))).read().split("\nrng = np.random")[0]; sys.argv=[sys.argv[0],tree,'1','1','layers']; exec(src)
text=open(os.path.join(here,'f_verify.py')).read(); exec(text.split("\nfor name, (cfgs, f, pol)")[0])
from ibc.robust_design import bound_scenarios, load_design
from ibc.tolerance_analysis import PreparedStudy, parameters_from_layers
from ibc.worst_case import LayerBox, Scattering, highest
for name,(cfgs,f,pol) in cases.items():
    layers=load_design(cfgs); params=parameters_from_layers(cfgs); study=PreparedStudy(layers,f,[0.,5.],[pol],params,lambda: False); box=LayerBox(study,bound_scenarios(64,len(params),12345)); t=Scattering(f,[0.,5.],pol,box)
    v,x=highest(t,range(2*len(f)),box.starts); i=int(v.argmax()); a,row=divmod(i,len(f)); stack=[]; pos=x[i]
    own={}
    for c,(p,w) in enumerate(zip(study.params,study.widths)): own.setdefault(p.layer,{})[p.key]=float(np.broadcast_to(w,len(f))[row])*pos[c]
    for j,(layer,prop) in enumerate(zip(layers,study.properties)):
        d=own.get(j,{})
        if layer.is_sheet: stack.append(('sheet',layer.sheet_resistance+d.get('sheet_resistance',0.)))
        else:
            e,m=(complex(np.asarray(q)[row]) for q in prop); stack.append(('slab',e+d.get('eps_real',0.)+1j*d.get('eps_imag',0.),m+d.get('mu_real',0.)+1j*d.get('mu_imag',0.),layer.thickness_m+d.get('thickness',0.)*.0254))
    print(f'{name}: worst found {v[i]:.3f} dB at {f[row]:.3f} GHz, {[0.,5.][a]:g} deg, {pol}; my own solver there {level(f[row],[0.,5.][a],pol,stack)[0]:.3f} dB; largest deviation used {np.abs(pos).max():.3f} of the tolerance')
