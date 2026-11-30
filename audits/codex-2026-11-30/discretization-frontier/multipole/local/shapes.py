"""Exact centered-polygon identity for this fresh run and a sphere-of-convergence check."""
import copy
import numpy as np

def decompose(snap):
    bodies=[]
    for seg in snap['segments']:
        props=tuple(seg['properties'])
        if props[0] not in ('2','3') or props[2]!='0' or props[4]!='0':raise ValueError('unsupported body')
        pts=np.array([[v['x1'],v['y1']] for v in seg['point_pairs']])
        ends=np.array([[v['x2'],v['y2']] for v in seg['point_pairs']])
        if not np.array_equal(ends,np.roll(pts,-1,axis=0)): raise ValueError('one closed polygon required')
        center=(pts.min(axis=0)+pts.max(axis=0))/2
        centered=pts-center; r=max(np.linalg.norm(centered,axis=1))
        sig=(props,centered.tobytes(),tuple(tuple(row) for row in snap['dielectrics']))
        model=copy.deepcopy(snap); model['segments']=[copy.deepcopy(seg)]; model['segment_count']=1
        for i,v in enumerate(model['segments'][0]['point_pairs']):
            for name,value in zip(('x1','y1','x2','y2'),(*centered[i],*centered[(i+1)%len(centered)])):v[name]=float(value)
        bodies.append((center,r,sig,model))
    if any(np.linalg.norm(a[0]-b[0])<=a[1]+b[1] for j,a in enumerate(bodies) for b in bodies[:j]):
        raise ValueError('circumscribing disks intersect')
    return bodies
