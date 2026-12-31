"""Isolated peak memory and CPU from matrix files to complex returns on C."""
from pathlib import Path
import json,subprocess,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R4'))
from coupled import (now,read,np,basis,sectors,length,rows,lu_factor,lu_solve,
                     residuals,memory,SPACES,rel,TESTS)

def run(work,label,variant):
    start=now()
    z,U=read(work)
    E,maps,_=basis(z,label[0])
    qs,_=sectors(U,E,maps[label[1:]])
    fit=variant!='plain'
    if fit:
        with np.load(work/'raw_info.npz') as a:
            D=length(a['t'],z['ed'],U[0],qs[0])
        obs=rows(variant)
        w=TESTS[variant][0]
        with np.load(work/'interior.npz') as a:
            H=a['H'][:,obs]
            b=a['b'][:,obs]
    amp=np.broadcast_to(z['fixed'],(18,3,2)).reshape(-1).copy()
    inc=np.zeros(2)
    for j,q in enumerate(qs):
        Z=np.load(work/f'Z{j}.npy',mmap_mode='r')
        A=q.conj().T@(q.T@Z.T).T
        del Z
        d=q.conj().T@z['drives'][j]
        fac=lu_factor(A,check_finite=False)
        if fit:
            tick=now()
            C=(q.T@H[j].T).T
            _,r,_=residuals(fac,C,D,d,b[j],[w])
            rhs=d+D[:,None]*r[w]
            inc+=now()-tick
            del C,r
        else:
            rhs=d
        x=lu_solve(fac,rhs,check_finite=False)
        amp-=np.sum(z['drives'][-j]*(q@x),axis=0)/(4*np.pi)
        del A,fac
    cpu,wall=now()-start
    rss=memory()
    with np.load(HERE/'center.npz') as a:
        assert a['case']=='C' and a['GHz']==z['GHz']==10
        expected=a[label+'_amp'][list(TESTS).index(variant)]
    error=rel(amp,expected)
    assert error<1.e-8
    return dict(method=label,variant=variant,cpu_s=cpu,elapsed_s=wall,MiB=rss,
        fit_core_cpu_s=inc[0],fit_core_elapsed_s=inc[1],relative_error=error)

def profile(work,extra=False):
    import pandas as pd
    out=[]
    spaces=['T12','G12'] if extra else SPACES
    for i,k in enumerate(spaces):
        choices=['weak','strong','half','near'] if extra else ['plain','W1']
        for v in (choices if i%2==0 else choices[::-1]):
            a=subprocess.check_output([sys.executable,'-B',__file__,work,k,v],text=True)
            result=json.loads(a)
            out.append(result)
            print(result,flush=True)
    name='isolated_settings.csv' if extra else 'isolated.csv'
    pd.DataFrame(out).to_csv(HERE/name,index=False)

def check():
    import pandas as pd
    d=pd.read_csv(HERE/'isolated.csv')
    assert len(d)==10 and not d.duplicated(['method','variant']).any()
    assert set(d.method)==set(SPACES) and set(d.variant)=={'plain','W1'}
    assert (d.relative_error<1.e-8).all()
    assert (d[['cpu_s','elapsed_s','MiB']]>0).all().all()
    np.testing.assert_array_equal(d.variant=='W1',d.fit_core_cpu_s>0)
    a=pd.read_csv(HERE/'isolated_settings.csv')
    assert len(a)==8 and not a.duplicated(['method','variant']).any()
    assert set(a.method)=={'T12','G12'} and set(a.variant)=={'weak','strong','near','half'}
    assert (a.relative_error<1.e-8).all()
    assert (a[['cpu_s','elapsed_s','MiB','fit_core_cpu_s']]>0).all().all()

if __name__=='__main__':
    if len(sys.argv)==2:
        profile(sys.argv[1])
        profile(sys.argv[1],True)
    else:print(json.dumps(run(Path(sys.argv[1]),*sys.argv[2:])))
