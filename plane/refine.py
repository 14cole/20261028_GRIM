"""Tighter volume mesh where 32x16 missed 0.1 dB at the worst look."""
import numpy as np,json
from reference import C,grid,green,wave,fft2,ifft2
from scipy.sparse.linalg import LinearOperator,gmres
from pathlib import Path
def via_fft(p,t,n):
    k=2*np.pi*5.1e9/C
    m=n//2
    xy,dx,dy=grid(.024,.012,n,m)
    w=k*k*(p-1)*dx*dy
    X,Y=np.meshgrid(np.arange(2*n),np.arange(2*m))
    H=w*fft2(green(k,np.minimum(X,2*n-X)*dx,np.minimum(Y,2*m-Y)*dy,dx,dy))
    b=wave(k,xy,[t])[:,0]
    def apply(x):
        return x-ifft2(fft2(x.reshape(m,n),s=H.shape)*H)[:m,:n].ravel()
    u,flag=gmres(LinearOperator((m*n,m*n),matvec=apply,dtype=complex),b,rtol=1e-12,restart=60)
    assert not flag
    return abs(w*b@u)
rows=list(map(json.loads,Path(__file__).with_name('results.jsonl').read_text().splitlines()))
for i in [22,28]:
    row=rows[i]
    prev=row['expected']
    for n in [32,64,128,256]:
        mag=via_fft(row['c'][4],row['angle'],n)
        print(i,row['angle'],n,mag,'reference change',20*np.log10(mag/prev),'error',20*np.log10(row['actual']/mag),flush=True)
        prev=mag
