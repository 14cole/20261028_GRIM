"""Inventory, mesh controls and isolated timings for the adjacent-panel path."""
from report import load,read,save
from pathlib import Path
import numpy as np

def mesh():
    ref,i,o=load(Path('raw/grain736-lu.json'))
    for n in (688,800):
        a,ii,oo=load(Path(f'mesh/fixed{n}.json'))
        assert np.array_equal(i,ii) and np.array_equal(o,oo)
        peak=np.max(abs(ref),axis=1,keepdims=True)
        w=abs(ref)/peak<1.e-4
        for j in [0,1]:
            z=abs(a[...,j])/peak[...,j]
            q=w[...,j]
            yield dict(n=n,polarization=('VV','HH')[j],change=float((abs(a-ref)/peak)[...,j].max()),
                dark=int(q.sum()),above=int((z[q]>=1.e-4).sum()),minimum=z[q].min(),maximum=z[q].max())
def corner():
    for obj in read(Path('bench/corner-bench.json')):
        a,b=map(np.array,obj['seconds'])
        x,y=obj['peak']
        yield dict(batch=obj['n'],pairs=len(a),faster=int((b<a).sum()),base_microseconds=np.median(a)*1.e6,
                   fast_microseconds=np.median(b)*1.e6,change_pct=100*(np.median(b)/np.median(a)-1),
                   base_bytes=x,fast_bytes=y,peak_change_pct=100*(y/x-1))
if __name__=='__main__':
    save('mesh.csv',list(mesh()))
    save('corner.csv',list(corner()))
