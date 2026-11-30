"""Detect nearby parallel interfaces and quantify source-panel length relative to clearance."""
from pathlib import Path
import json
import numpy as np
from multitrace import parse, panels,C0

def audit(geo,f,degree,depth,factor):
    ed,mat=parse(geo); k=2*np.pi*f*1e9/C0
    mesh,_,_=panels(ed,mat,k,depth,.4,True,factor)
    lam=2*np.pi/(k*max(abs(np.sqrt(e*m)) for e,m in mat.values()))
    def cross(a,b): return a[0]*b[1]-a[1]*b[0]
    segments=[]
    for i,(a,b,l,r) in enumerate(ed):
        tangent=b-a;length=np.linalg.norm(tangent);unit=tangent/length
        for j,(c,d,ll,rr) in enumerate(ed):
            if i==j or not ({l,r} & {ll,rr})-{-1}:continue
            vu=(d-c)/np.linalg.norm(d-c)
            if abs(unit@vu)<.995:continue
            height=np.abs([cross(unit,c-a),cross(unit,d-a)])
            if height.min()<1e-12 or height.max()>.04*lam:continue
            lo,hi=sorted(((c-a)@unit,(d-a)@unit))
            lo=max(lo,0.); hi=min(hi,length)
            if hi<=lo+1e-12:continue
            local=[]
            for s,e,ml,mr in mesh:
                if (ml,mr)!=(l,r) or max(abs(cross(unit,s-a)),abs(cross(unit,e-a)))>1e-12: continue
                xs=sorted(((s-a)@unit,(e-a)@unit))
                if min(hi,xs[1])-max(lo,xs[0])>1e-12:local.append(np.linalg.norm(e-s))
            if not local:raise ValueError('unresolved panel map')
            segments.append(dict(source=i,neighbor=j,clearance_range_m=height.tolist(),overlap_m=hi-lo,panels=len(local),max_full_panel_m=max(local),max_ratio=max(local)/height.min()))
    balance={}
    # Region outward normals and the condition that each region boundary closes.
    for reg in mat:
        oriented={}
        for a,b,l,r in ed:
            if reg not in (l,r):continue
            frm,to=(a,b) if r==reg else (b,a)
            for z,sign in ((frm,-1),(to,1)):
                key=tuple(np.round(z,12));oriented[key]=oriented.get(key,0)+sign
        balance[str(reg)]=int(sum(abs(j) for j in oriented.values()))
    assert all(v==0 for v in balance.values())
    return dict(closure_defects=balance,near_pairs=segments)
root=Path(__file__).resolve().parent
if __name__=='__main__':
    data={}
    for tag,f in [('held',4.347601665727379),('twin',5.)]:
        for factor in (0.,4.):
            rec=audit(root/'inputs'/(tag+'.geo'),f,5,4,factor)
            if factor:assert all(p['max_ratio']<4.1 for p in rec['near_pairs'])
            data[f'{tag}-{factor}']=rec
    (root/'geometry-guard.json').write_text(json.dumps(data,indent=2)+'\n')
    for key,v in data.items():
        print(key,len(v['near_pairs']),max(p['max_ratio'] for p in v['near_pairs']))
