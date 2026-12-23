"""tune.py SPEC GHZ CHANNEL OUT: the resonance of the discrete dense system nearest GHZ, on a fixed mesh. Dense LU only."""
import sys,json,os
sys.argv,av=[sys.argv[0],sys.argv[1],'dense',sys.argv[4]],sys.argv
import solve,resonance,numpy as np
spec=json.load(open(av[1]));scene=solve.build(spec);c=dict(VV=0,HH=1)[av[3]];log=[]
def r(x):
    y=solve.request(scene,float(x),[95.],'dense',strict=False)[0][0,c];log.append((float(x),y.real,y.imag));return y
f0=float(av[2]);w=f0*float(os.environ.get('WINDOW','3e-4'));best=None
for k in range(5):
    f=f0+w*np.linspace(-1,1,6);q=resonance.aaa(f,[r(x) for x in f],2)
    q=[x for x in q if abs(x-f0)<6*w];p=min(q,key=lambda x:abs(x.imag)) if q else None
    print(k,f0,w,p,'Q=%.4g'%(p.real/2/abs(p.imag)) if p is not None else '',flush=True)
    if p is None:w*=3;continue
    done=best is not None and abs(p-best)<.02*abs(p.imag);best=p;f0=p.real;w=min(w,max(3*abs(p.imag),1e-3*w))
    if done:break
json.dump(dict(name=spec['name'],channel=av[3],ghz=best.real,half_width=abs(best.imag),Q=best.real/2/abs(best.imag),evaluations=log),open(av[4],'w'))
