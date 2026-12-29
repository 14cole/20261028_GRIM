"""Two halves of one body in frequency, one or both with a moved phase center: what CEM Tools and Plotting do on Join. Run in an empty folder, with the checkout, its tools/GHOST and orchestration/checks on PYTHONPATH."""
import json, pathlib, sys, numpy as np
from probe_kit import point_targets
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets import transforms
from ghost_backend.data_tools.cem_tools import operations as op, grim_native as g
az=np.arange(-40.,41.,1.); el=np.array([0.]); f=np.arange(8.,12.01,.1)
def make(freq):
    return RcsGrid(az,el,freq,['VV','HH'],rcs=point_targets(az,el,freq),extra={'time_convention':'exp(+jwt)','phase_reference':'origin=(0,0,0)'})
low,high=make(f[:20]),make(f[20:])
moved=transforms.translate_phase_center(high,x_m=.1,y_m=0.,z_m=0.)
here=pathlib.Path('.'); low.save(str(here/'low.grim')); moved.save(str(here/'high_moved.grim')); high.save(str(here/'high.grim'))
def joined(*names):
    data=[g.load_grim(pathlib.Path(n)) for n in names]
    return g.join_payloads(data,axis='frequencies',labels=list(names))
for names in (('low.grim','high.grim'),('low.grim','high_moved.grim')):
    try: out=joined(*names)
    except Exception as e: print(names,'refused:',type(e).__name__,e); continue
    truth=make(f).rcs; got=RcsGrid.load(str(g.save_grim_atomic(out,here/'joined.grim')) if False else str(here/'joined.grim')) if False else None
    path=here/('joined_'+names[1]); 
    try: g.save_grim_atomic(path,out)
    except TypeError: g.save_grim_atomic(out,path)
    back=RcsGrid.load(str(path)); err=np.abs(back.rcs-truth)/np.sqrt(np.mean(np.abs(truth)**2))
    print(names,'joined; relative error of the field below / above 10 GHz:',round(float(err[:,:,:20].max()),6),round(float(err[:,:,20:].max()),3))
    print('   says about its phase center:',{k:str(v)[:150] for k,v in back.extra.items() if 'phase' in k})
a=transforms.translate_phase_center(low,x_m=.1,y_m=0.,z_m=0.); a.save('low_moved.grim')
out=joined('low_moved.grim','high_moved.grim')
import warnings
try: g.save_grim_atomic(pathlib.Path('both.grim'),out)
except TypeError: g.save_grim_atomic(out,pathlib.Path('both.grim'))
b=RcsGrid.load('both.grim'); print('CEM Tools, both moved alike:',{k:str(v)[:230] for k,v in b.extra.items() if 'phase' in k})
j=RcsGrid.join_many(a,moved); print('Plotting, both moved alike:',{k:str(v)[:230] for k,v in j.extra.items() if 'phase' in k})
j=RcsGrid.join_many(low,moved); print('Plotting, one moved: keys',sorted(j.extra)[:20], '| history', str(j.history)[:300])
truth=make(f).rcs; print('   relative error below / above 10 GHz', [round(float((np.abs(j.rcs-truth)/np.sqrt(np.mean(np.abs(truth)**2)))[:,:,s].max()),3) for s in (slice(0,20),slice(20,None))])
