"""Held-back field cases and prior runs with the external trial."""
from replay import *
from lips7 import EXTRA
from nearby7 import trial
if __name__=='__main__':
    method=sys.argv[1]
    assert method in ['new','retry','union','union_flip','raw']
    origin()
    with trial(method):
        if method in ('retry','raw'):
            suite(method)
            regress(method)
            solid(method)
        CASES.clear()
        CASES.update(EXTRA)
        data={}
        for name in EXTRA:
            for label,bounce in [('one',1),('auto',None)]:
                z=body.run(name,method,bounce)
                data.update({name+'_'+label+'_'+k:v for k,v in z.items()})
                print(method,name,label,z['rim_mm'],z['grouped_rim_mm'],z['cpu_s'],flush=True)
        np.savez_compressed(HERE/f'extra_{method}.npz',**data)
    origin()
