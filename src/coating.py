"""Paired all-row attribution of the coated, offset PEC control on unmodified main."""
import os,sys,json,hashlib,time
from pathlib import Path
import numpy as np
from unittest.mock import patch
import model
from mono import mono
from scenes import spec
from score import scores
def run(path,n,degree,f,threads):
    tag=f'c{n}p{degree}f{int(round(100*f))}t{threads}'
    spec['coat']=n,f,degree
    out={}
    orig=model.b.sweep.solve
    for mode,rhs in [('standard','auto'),('standard','off'),('weighted','auto'),('weighted','off'),('dense','off')]:
        label=mode+'_'+rhs
        it=0
        def hook(fac,b,*args,**kw):
            nonlocal it
            before=b.copy()
            x=orig(fac,b,*args,**kw)
            def block(key):return path/f'{key}{it}.npz'
            if mode!='dense':
                np.savez(block(label),b=before,x=x,r=before-fac.a.matmul(x))
            else:
                for key,r in out.items():
                    with np.load(block(key),allow_pickle=False) as data:
                        assert np.array_equal(before,data['b'])
                        y=data['x'];ret=data['r']
                    full=before-fac.a@y
                    q=dict(batch=it,columns=len(y.T))
                    for a,z in [('full',full),('retained',ret),('operator',full-ret)]:
                        ph,eq=fac.backward_errors_by_column(y,before,z)
                        q[a]=dict(ph=float(ph.max()),eq=float(eq.max()),miss=int(np.count_nonzero(eq>1e-12)),pmiss=int(np.count_nonzero(ph>1e-12)),worst=int(np.argmax(eq)))
                        norms=abs(z)/fac._condition_scaling[0][:,None]
                        group=norms.reshape(3,-1,y.shape[1]).sum(axis=1)
                        q[a]['shares']=(group.sum(axis=1)/group.sum()).tolist()
                    r['audit'].append(q)
            it+=1
            return x
        with patch.object(model.b.sweep,'solve',hook):
            a,r=mono('coat',n,f,np.arange(361.),mode,rhs,threads)
        assert it==4
        np.save(path/f'{label}.npy',a)
        r.update(audit=[])
        out[label]=r
        print(tag,label,r['gate'],round(r['seconds'],1),flush=True)
    for key,r in out.items():
        w=np.load(path/f'{key}.npy')
        r['error']=scores(w[None],a[None])
        r['vv_hh']=(abs(w-a).max(axis=0)/abs(a).max(axis=0)).tolist()
    np.save('coat/'+tag+'.npy',a)
    with open(f'coat/{tag}.json','x') as fp:json.dump(out,fp,allow_nan=False)
if __name__=='__main__':run(Path(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]))
