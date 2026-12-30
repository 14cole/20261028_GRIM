"""Exercise selected R1–R3 controls through the standalone patch in a fresh process."""
from pathlib import Path
import os,sys,time,resource
import numpy as np

HERE=Path(__file__).resolve().parent
root=Path(os.environ['GRIM_ROOT']).resolve()
assert not (root/'.git').exists()
mode=int(sys.argv[1])
sys.path.insert(0,str(HERE.parent/f'R{mode}'))
start,wall=time.process_time(),time.perf_counter()
data={}
if mode==1:
    from mixed import cases,slot,checks,AZ,bodies
    for name,t,el,f in [('picked',slot(),9.,3.387),('F',dict((k,t) for k,t,_ in bodies())['F'],8.,3.4)]:
        for label,ff in [('alone',[f]),('list',[f,7.])]:
            data[name+'_'+label]=checks.saved(t,AZ,el,np.array(ff))[:,0]
    for name,t,el,fs in cases():
        if name=='slot':
            z=np.full(len(fs),100.+80j)
            data['slot_uniform']=checks.saved(t,AZ,el,fs,z)
            z[0]=0.
            data['slot_partition']=checks.saved(t,AZ,el,fs,z)
elif mode==2:
    from replay import body,CASES
    from lips7 import EXTRA
    CASES.clear()
    CASES.update(EXTRA)
    for key in ['J','foil','L']:
        for name,count in [('one',1),('auto',None)]:
            x=body.run(key,'base',count)
            for field in ('amp','batch'):
                data[f'{key}_{name}_{field}']=x[field]
elif mode==3:
    from trial import old,body
    angles=np.load(HERE.parent/'R3/sweep_local.npz')['az_deg']
    for i in [1057,1043]:
        t=old.fixture(i)[0]
        for label,xyz,az in [('base',t,angles),('mirror',t*[-1,1,1],180-angles)]:
            b=body(xyz,'stock')
            data[f'{i}_{label}']=old.fields(b,az,np.array([5.]))[:,0]
else:
    raise ValueError('Unknown suite')
for name,mod in list(sys.modules.items()):
    if name.split('.')[0] in ('GRIM_Backend','ghost_backend') and getattr(mod,'__file__',None):
        assert Path(mod.__file__).resolve().is_relative_to(root),name
np.savez_compressed(HERE/'trial'/f'smoke{mode}.npz',**data,cpu_s=time.process_time()-start,
                    wall_s=time.perf_counter()-wall,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
