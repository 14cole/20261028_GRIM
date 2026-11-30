"""Run a coarse independent reference score, then cross-qualify any provisional miss."""
import sys,subprocess,os,json,shutil
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
checkout,scene,freq,tol=sys.argv[1:]
f=float(freq);identifier=f'{scene}-{f:g}-{tol}-1.5'
path=root/'results'/identifier
doc=json.loads((path/'record.json').read_text())
if not doc['accepted']:sys.exit(0)
def one(n,p):
 out=root/'references'/f'{scene}-{f:g}-s{n}-P{p}'
 dest=root/'reference_tools'/f'results_{f:g}ghz'/f'{scene}-n{n}-r1.00-p{p}-dense-0'
 subprocess.run(['taskset','-c',os.environ.get('CPU','2'),sys.executable,'reference_tools/run.py',checkout,scene,str(n),'1',str(p),'dense','0','--ghz',freq],check=True)
 for ext in ('npz','json'):
    shutil.copyfile(Path(str(dest)+'.'+ext),Path(str(out)+'.'+ext))
 with np.load(path/'fields.npz') as z,np.load(Path(str(out)+'.npz')) as ref:
    return max(np.max(abs(z[k]-ref[k]))/np.max(abs(ref[k])) for k in ('TE','TM'))
score=one(48,3)
print(identifier,'independent P3 s48 worst',score,flush=True)
# Every suspected miss and the narrow band just below the limit needs further independent checks.
if score>float(tol)*.85:
 print('P3 s80',one(80,3),'P2 s80',one(80,2),flush=True)
