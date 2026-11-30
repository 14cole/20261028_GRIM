"""Single-cylinder and geometry semantics checks, plus a small array size ladder."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('--jobs',action='store_true')
a=p.parse_args(); checkout=a.checkout.resolve();root=Path(__file__).resolve().parent;os.chdir(root)
if a.jobs:
    subprocess.run([sys.executable,'fixtures.py'],check=True)
    for geom,side,method,L in [('array3',64,'modes',12),('array3',64,'modes',24),('array3',64,'modes',36),('array4',64,'modes',12),('array4',64,'modes',24),('array3',32,'production',0),('array3',64,'production',0)]:
        tag=f'{geom}-15-{method}-{L}-{side}'
        t=time.perf_counter()
        argv=[sys.executable,'job.py',str(checkout),f'fixtures/{geom}-{side}.geo','15',method,str(L),'results/'+tag]
        run=subprocess.run(argv,env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'},text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
        (root/'results'/(tag+'.host.json')).write_text(json.dumps({'exit':run.returncode,'elapsed_process_s':time.perf_counter()-t,'log':run.stdout},indent=2)+'\n')
        print(tag,run.returncode,run.stdout[-120:],flush=True)
sys.path.insert(0,str(checkout/'tools/GHOST'))
from ghost_backend.validation.cylinder import pec_cylinder_backscatter_amplitude,sigma_dielectric_cylinder,sigma_coated_pec_cylinder
k=2*np.pi*5e9/299792458.;angles=np.deg2rad(np.arange(0,360,2)); direction=np.array([np.cos(angles),np.sin(angles)])
res={}
for geom in ('pec','dielectric','coated'):
    with np.load(f'results/{geom}-5-l24.npz') as z:
        for pol in ('TE','TM'):
            field=z[pol]
            if geom=='pec':
                ref=pec_cylinder_backscatter_amplitude(.012,5e9,pol)*np.exp(2j*k*(np.array([-.021,.006])@direction))
                err=max(abs(field-ref))/max(abs(ref))
            else:
                if geom=='dielectric': width=sigma_dielectric_cylinder(.009,3.2-.14j,1.15-.03j,5e9,pol)
                else: width=sigma_coated_pec_cylinder(.006,.009,3.2-.14j,1.15-.03j,5e9,pol)
                err=max(abs(abs(field)**2/(4*k)/width-1))
            res[geom+'-'+pol]=float(err)
(root/'results/isolated-check.json').write_text(json.dumps(res,indent=2)+'\n')
print(res)
assert max(res.values())<1e-12
