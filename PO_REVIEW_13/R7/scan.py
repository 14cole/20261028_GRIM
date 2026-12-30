"""Interpolate phase-compensated matrix entries. Always solve each linear system."""
from pathlib import Path
import sys,resource,time
import numpy as np
HERE=Path(__file__).resolve().parent
R1=HERE.parent/'R1'
sys.path.insert(0,str(R1))
import field
from field import whole
NODES=np.array([-5.,-1.,0.,1.,5.])
def interp(nodes,vals,x):
    t=np.zeros_like(vals[0])
    for a,v in zip(nodes,vals):
        rest=nodes[nodes!=a]
        t+=np.prod((x-rest)/(a-rest))*v
    return t

def scan(folder,order):
    t,w=time.process_time(),time.perf_counter()
    p,ix,left,right=field.geo()
    L=p.shape[1]
    z=np.r_[p[0,:,0,2]+.5*(p[0,:,3,2]-p[0,:,0,2]),p[0,1:,0,2]]
    assert len(z)==2*L-1
    phase=2j*np.pi*abs(z[:,None]-z[None,:])/299.792458
    def read(x):return np.load(Path(folder)/f'm{order}_{10000+x:g}.npy')
    H=[read(n)*np.exp(phase*n) for n in NODES]
    def build(x):return interp(NODES,H,x)*np.exp(-phase*x)
    direct=read(-.5)
    e=whole.relative(build(-.5),direct)
    print('matrix check',order,e,flush=True)
    assert e<1.e-9
    # The driving/receiving waves are recomputed by direct quadrature.
    rows={}
    def sample(x):
        x=round(float(x),8)
        if x not in rows:
            k=2*np.pi*(10000+x)/299.792458
            b,c=field.drive(p,ix,k,6,np.array([0]))
            v,d,i=field.solve(build(x),b,c)
            if x==-.5:
                f,g,j=field.solve(direct,b,c)
                test=np.array([whole.relative(v,f),abs(d[0]/g[0]-1),whole.relative(i,j)])
                print('response checks',test,flush=True)
                assert max(test)<1.e-6
            else:test=np.zeros(3)
            rows[x]=(v[0],d,i[0],test)
    for x in np.r_[NODES,[-.75,.75],np.arange(-50,51,2)/100,np.arange(-4,5)/4]:
        sample(x)
    coarse=max(rows,key=lambda n:rows[n][1][0])
    print('coarse peak',order,coarse,rows[coarse][1],flush=True)
    for j in range(-12,13):sample(coarse+.002*j)
    freq=np.array(sorted(rows))
    values,diag,current,audit=map(np.stack,zip(*(rows[x] for x in freq)))
    print('peak',order,freq[np.argmax(diag[:,0])],diag[:,0].max(),flush=True)
    np.savez_compressed(HERE/f'scan{order}.npz',MHz=10000+freq,amp=values,diag=diag,current=current,
       test=audit.max(0),matrix_error=e,order=order,nodes=NODES,cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
       peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)

if __name__=='__main__':scan(sys.argv[1],sys.argv[2])
