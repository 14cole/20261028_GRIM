import sys
from pathlib import Path
sys.path.insert(0,'src/tools/FREDDY')
from ibc import compute as c
print(c.__file__,flush=True)
assert Path(c.__file__).resolve().is_relative_to(Path('src').resolve())
import numpy as np
def case(name):return np.load('cases/t5pub_'+name+'.npz')
def slab(d,t):return c.LoadedLayer(d,False,0,t,None)
def bulk(d,f,e,m):return slab(d,c.MaterialTable(f.tolist(),e.tolist(),m.tolist()))
def sheet(r):return c.LoadedLayer(0,False,0,None,None,True,r)
def normal(f,layers):
    z=np.array(c.compute_stack_impedance_many(f,layers,'pec'))
    return (z-c.ETA0)/(z+c.ETA0)
s=case('screens')
r,a,b=s['Rs']
if 'fault' in sys.argv:
    import importlib.util,tempfile
    with tempfile.TemporaryDirectory(dir='out') as root:
        mutant=Path(root)/'compute.py'
        mutant.write_text(Path(c.__file__).read_text().replace('complex(layer.sheet_resistance, 0.0)','complex(1.01*layer.sheet_resistance, 0.0)',1))
        spec=importlib.util.spec_from_file_location('ibc.t5pub_mutant',mutant)
        mod=importlib.util.module_from_spec(spec)
        sys.modules[spec.name]=mod
        spec.loader.exec_module(mod)
        c=mod
air=slab(float(s["d"]),c.ConstantMaterial(1.,1.))
for k,ls in [('S',[sheet(r),air]),('J',[sheet(a),air,sheet(b),air])]:
    g=normal(s['f'].tolist(),ls)
    print(k,np.max(abs(g-s[k])),abs(g[900]),flush=True)
    assert (np.max(abs(g-s[k]))>1e-6)==('fault' in sys.argv)
if 'fault' in sys.argv:sys.exit()
p=case('plates')
f=p['f'][::-1].copy()
for idx in (0,1):
    ls=[bulk(.005/(idx+1),f,e[::-1],np.ones_like(f)) for e in p['materials'+str(idx)]]
    prop=c.prepare_layer_properties_many(f.tolist(),ls)
    for pol in ('te','tm'):
        gamma=[]
        for angle in p['angle']:
            o=c.compute_angle_metrics_many(f.tolist(),angle,ls,pol,prepared_properties=prop,return_arrays=True)
            gamma.append(10**(o['metal_loss_db']/20)*np.exp(1j*np.deg2rad(o['metal_phase_deg'])))
        g=np.asarray(gamma)[:,::-1]
        print(idx,pol,g.size,np.max(abs(g-p[pol+str(idx)])),flush=True)
        assert np.max(abs(g-p[pol+str(idx)]))<1e-6
        if pol=='te':
            print('score',p['w']@(-np.log(abs(g)))@p['v']/(2*np.pi**2*.005*np.pi/4),flush=True)
q=case('bound')
f=q['f']
for key in ('mag','mag2'):
    ls=[bulk(d,f,e,e) for d,e in zip(q[key+'d'],q[key+'mat'])]
    g=normal(f.tolist(),ls)
    integral=np.trapezoid(np.log(abs(g)),299792458/(f*1e9)) if hasattr(np,'trapezoid') else np.trapz(np.log(abs(g)),299792458/(f*1e9))
    print(key,g.size,np.max(abs(g-q[key])),integral/q[key+'limit'],q[key+'exact']/q[key+'limit'],flush=True)
    assert np.max(abs(g-q[key]))<1e-6 and integral<q[key+'limit']
