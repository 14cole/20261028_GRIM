"""tune_condition.py SPEC LO HI OUT: a trapped mode from the dense condition estimate, whose reciprocal is linear in distance from the resonance."""
import sys,json
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp
av=sys.argv;sys.argv=['x',av[1],'dense','x'];import solve,numpy as np
spec=json.load(open(av[1]));scene=solve.build(spec)
def c(f):
    y,m,_=solve.request(scene,float(f),[95.],'dense',strict=False);return m['condition_est_max'],y[0,1]
lo,hi=float(av[2]),float(av[3]);log=[]
with ProcessPoolExecutor(4,mp.get_context('fork')) as ex:
    for k in range(5):
        f=np.linspace(lo,hi,8);v=np.array([x[0] for x in ex.map(c,f)]);log+=[(float(a),float(b)) for a,b in zip(f,v)];i=int(v.argmax());h=f[1]-f[0]
        # signed reciprocal is a straight line through zero at the resonance
        best=min(((np.polyfit(f[j],np.where(f[j]<t,-1,1)/v[j],1),t) for t in (f[i]-h/2,f[i]+h/2) for j in [slice(max(0,i-2),i+3)]),key=lambda q:np.abs(np.polyval(q[0],f[max(0,i-2):i+3])-np.where(f[max(0,i-2):i+3]<q[1],-1,1)/v[max(0,i-2):i+3]).max())
        f0=-best[0][1]/best[0][0];print(k,f0,v.max(),h,flush=True);lo,hi=f0-h/3,f0+h/3
json.dump(dict(name=spec['name'],channel='HH',ghz=float(f0),half_width=None,Q=None,condition=float(v.max()),evaluations=log),open(av[4],'w'))
