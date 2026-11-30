"""Freeze the realized L4 partition, then move its first knot at true corners to the baseline distance."""
import argparse
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser(description=__doc__);p.add_argument('case');p.add_argument('state',choices=['initial','accepted']);a=p.parse_args()
root=Path(__file__).resolve().parent
out=root/'interventions';out.mkdir(exist_ok=True)
base=np.load(root/f'traced/{a.case}-L0/fields.npz');graded=np.load(root/f'traced/{a.case}-L4/fields.npz');k={'initial':1,'accepted':2}[a.state]

def knots(z,k,owner,x,y):
    xy=z[f'{k}_endpoints'];o=z[f'{k}_owner']; d=y-x;n=np.linalg.norm(d)
    v=xy.reshape((-1,2,2))-x
    along=(v@d)/n**2
    normal=np.abs(v[:,:,0]*d[1]-v[:,:,1]*d[0])/n
    keep=(o==owner)&(normal.max(1)<1e-9)&(along.min(1)>-1e-10)&(along.max(1)<1+1e-10)
    ab=np.sort(along[keep],axis=1);ab=ab[np.argsort(ab[:,0])]
    assert len(ab)>0 and abs(ab[0,0])<1e-9 and abs(ab[-1,1]-1)<1e-9
    assert np.allclose(ab[:-1,1],ab[1:,0],rtol=0,atol=1e-11)
    return np.r_[0, ab[:-1,1],1]
for mode in ['frozen','first','all']:
    lines=[];header=True;physical_count=0;altered=0
    for raw in (root/f'claude-fixtures/{a.case}-L0.geo').read_text().splitlines():
        if raw.startswith('Segment:'):
            owner=raw.split(':',1)[1].split()[0];header=False
        if raw.startswith('IBCS_Resistances:'):header=True
        if raw.startswith('properties:'):
            words=raw.split();words[2]='-5';lines.append(' '.join(words));continue
        if header or raw.startswith('Segment:') or not raw.strip():lines.append(raw);continue
        x,y=np.array([float(v) for v in raw.split()]).reshape(2,2)
        b=knots(base,1,owner,x,y);g=knots(graded,k,owner,x,y)
        if mode=='first' and min(len(b),len(g))>=4:
            first=min(g[1],b[1]);last=max(g[-2],b[-2]);altered+=int(first<g[1]-1e-12)+int(last>g[-2]+1e-12);g[1]=first;g[-2]=last
        if mode=='all':g=np.array(sorted(set(np.round(np.r_[b,g],12))))
        for lo,hi in zip(g[:-1],g[1:]):
            if hi-lo<1e-10:continue
            z1=x if lo==0 else x+(y-x)*lo;z2=y if hi==1 else x+(y-x)*hi
            lines.append(' '.join(format(v,'.17g') for v in [*z1,*z2]));physical_count+=1
    (out/f'{a.case}-{a.state}-{mode}.geo').write_text('\n'.join(lines)+'\n')
    print(a.case,a.state,mode,physical_count,altered)
