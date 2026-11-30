"""Exactly the same eight-sided transmission boundary with controlled panel lengths."""
from pathlib import Path
import json
import numpy as np

here=Path(__file__).resolve().parent
xy=np.array([[-72,-43],[62,-43],[72,-16],[13,-13],[18,19],[76,28],[64,58],[-64,50]],float)*.001
following=np.roll(xy,-1,axis=0)
assert (xy[:,0]*following[:,1]-following[:,0]*xy[:,1]).sum()>0
media=(3.4,-.19,1.06,-.018)
def make(label,per_edge,ratio=1.,layers=0,explicit=True):
    weights=np.ones(per_edge)
    if layers:
        for j in range(layers): weights[j]=weights[-j-1]=ratio**(layers-j)
    f=np.r_[0.,np.cumsum(weights)/weights.sum()]
    points=[]
    for a,b in zip(xy,np.roll(xy,-1,axis=0)):
        if explicit: points.extend(a+(b-a)*f[:-1,None])
        else: points.append(a)
    points=np.asarray(points)[::-1]
    props=1 if explicit else per_edge
    lines=['Title: Asymmetric recessed dielectric prism','Segment: dielectric outline',f'properties: 3 {props} 0 1 0']
    for a,b in zip(points,np.roll(points,-1,axis=0)):
        lines.append(' '.join(format(float(x),'.17g') for x in (*a,*b)))
    lines+=['IBCS_Resistances:','','Dielectrics:','1 '+' '.join(str(x) for x in media),'']
    (here/'fixtures'/(label+'.geo')).write_text('\n'.join(lines))
    lens=np.linalg.norm(points-np.roll(points,-1,axis=0),axis=1)
    return dict(edges=len(points),subdivisions_each=props,min_spacing=lens.min()/props,max_spacing=lens.max()/props,ratio=ratio,layers=layers)

if __name__=='__main__':
    (here/'fixtures').mkdir(exist_ok=True)
    cases={k:make(k,64,r,l) for k,r,l in [('uniform',1.,0),('half',.5,3),('quarter',.25,3)]}
    for n in [40,64,88]:
        label=f'ref{n}';cases[label]=make(label,n,explicit=False)
    (here/'fixtures'/'spec.json').write_text(json.dumps(dict(vertices=xy.tolist(),eps=media[:2],mu=media[2:],freq_ghz=4.,cases=cases),indent=2)+'\n')
