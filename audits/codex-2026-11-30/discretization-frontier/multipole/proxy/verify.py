"""Re-read fields from all independent paths and calculate gap/expansion disk clearances."""
from pathlib import Path
import json,numpy as np
p=Path(__file__).resolve().parent;r=p/'results';old=p.parent/'local/results'
def diff(f,g):
    with np.load(f) as x,np.load(g) as y:
        for z in [x,y]:
            assert np.array_equal(z['angles'],np.arange(0,360,2))
            assert all(z[k].shape==(180,) and np.iscomplexobj(z[k]) and np.isfinite(z[k]).all() for k in ('TE','TM'))
        return {k:float(np.max(np.abs(x[k]-y[k]))/np.max(np.abs(y[k]))) for k in ('TE','TM')}
def geo(name):
    rings=[];lines=[]
    for line in (p.parent/'local'/(name+'.geo')).read_text().splitlines():
        if line.startswith('Segment:'):
            arr=[];rings.append(arr)
        vals=line.split()
        if rings and len(vals)==4:
            try: arr.append([float(v) for v in vals[:2]])
            except ValueError: pass
    return [np.array(x) for x in rings]
def geo_clearance(polys):
    a,b=polys
    def directed(p,q):
        edge=np.roll(q,-1,axis=0)-q;off=p[:,None,:]-q[None,:,:]
        t=np.einsum('pqd,qd->pq',off,edge)/(edge**2).sum(axis=1);d=off-np.clip(t,0,1)[:,:,None]*edge[None,:,:]
        return np.linalg.norm(d,axis=2).min()
    # These specific two convex polygons are disjoint, so an endpoint realizes min.
    cs=[(q.min(axis=0)+q.max(axis=0))/2 for q in polys]
    rs=[max(np.linalg.norm(q-c,axis=1)) for q,c in zip(polys,cs)];dist=np.linalg.norm(cs[0]-cs[1])
    return {'physical_gap_mm':float(min(directed(a,b),directed(b,a))*1000),'bbox_centered_enclosing_radii_mm':[1000*r for r in rs],'disk_clearance_mm':1000*(dist-sum(rs))}
ref=r/'near-5-fine-l0-s48-q48.npz';s7=r/'near-5-l7-s6-q32.npz';s19=r/'near-5-l19-s6-q32.npz'
results={'geometry':{k:geo_clearance(geo(k)) for k in ('near','overlap')},
         'previous_vs_new_reference':diff(old/'near-5-fine-l0-s24-q40.npz',ref),
         'legacy19_vs_reference':diff(old/'near-5-map-l19-s6-q40.npz',ref),
         'legacy7_vs_direct7':diff(old/'near-5-map-l7-s6-q40.npz',s7),
         'angular_19_to_48_coarse_mesh':diff(s19,r/'near-5-l48-s6-q48.npz'),
         'angular_19_to_32_sub24':diff(r/'near-5-l19-s24-q32.npz',r/'near-5-l32-s24-q32.npz'),
         'gauss_32_to_48_sub24':diff(r/'near-5-l19-s24-q32.npz',r/'near-5-l19-s24-q48.npz'),
         'direct_vs_P3_48':{n.stem:diff(n,ref) for n in sorted(r.glob('near-5-l*.npz'))},
         'outer_checks':{}}
for stem,base in [('pair-5-l19-s6-q32','pair-5-fine-l0-s24-q40'),('six-15-l19-s16-q32','six-15-fine-l0-s24-q40'),('twenty-15-l19-s16-q32','twenty-15-fine-l0-s12-q40')]:
    results['outer_checks'][stem]=diff(r/(stem+'.npz'),old/(base+'.npz'))
assert min(results['legacy19_vs_reference'].values())>20
assert max(results['legacy7_vs_direct7'].values())<1e-11
assert max(results['direct_vs_P3_48'][s19.stem].values())<0.001
assert max(results['gauss_32_to_48_sub24'].values())<1e-11
assert json.loads((r/'overlap-5-l19-s6-q32.host.json').read_text())['exit']!=0
print(json.dumps(results,indent=2))
