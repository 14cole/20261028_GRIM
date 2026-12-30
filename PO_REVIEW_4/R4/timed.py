"""One process per timing, same modes and receive grid for direct and reused LU."""
from coupling import *
import subprocess

def measure(case,f,method):
    tick,wall=time.process_time(),time.perf_counter()
    if method in ('piece20','piece36'):
        from bor import solve
        length=int(method[-2:])
        v=solve(case,f,False,60,56,'cfie')[0]+solve(case,f,True,length,56,'cfie')[0]-solve(case,f,False,length,56,'cfie')[0]
        b=np.load(HERE/f'bor_{case}_{f}.npz')
        target=b['c_56_60_0']+b[f'c_56_{length}_1']-b[f'c_56_{length}_0']
    else:
        if method=='coupled':bare=solver(case,f,False)
        attached=solver(case,f,True)
        a=np.zeros((len(EL),2),complex)
        for m in range(M+1):
            if method=='coupled':
                old=matrix(bare,m)
                H,_=factor(old)
            Z=matrix(attached,m)
            Q=attached.basis_transform(m)
            B=Q.conj().T@attached.rhs_vv_hh_batch(m,TH,efie_scale=.5,mfie_scale=.5*ETA0)
            if method=='whole':
                H,_=factor(Z)
                J=lu_solve(H,B)
            elif method=='coupled':
                J,_,_=apply(H,old,Z,B,mapping(bare,attached,m,True),True)
            else:raise ValueError(method)
            a+=(1 if m==0 else 2)*attached.farfield_vv_hh_batch(m,Q@J,TH).T
        if method=='coupled':bare.close_streaming()
        attached.close_streaming()
        v=a[IDX]
        target=np.load(HERE/f'bor_{case}_{f}.npz')['c_56_60_1']
    row=dict(case=case,GHz=f,method=method,cpu_s=time.process_time()-tick,wall_s=time.perf_counter()-wall,
             peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    np.testing.assert_allclose(v,target,atol=1e-10,rtol=0)
    print(','.join(str(x) for x in row.values()))

if __name__=='__main__':
    if len(sys.argv)>1:
        measure(sys.argv[1],int(sys.argv[2]),sys.argv[3])
    else:
        with (HERE/'timed.csv').open('w') as dest:
            print('case,GHz,method,cpu_s,wall_s,peak_MiB',file=dest,flush=True)
            for case in CASES:
                for f in FREQ:
                    for m in ('whole','coupled','piece20','piece36'):
                        run=subprocess.check_output([sys.executable,'-B',__file__,case,str(f),m],text=True)
                        row=run.strip().splitlines()[-1]
                        print(row,flush=True)
                        print(row,file=dest,flush=True)
