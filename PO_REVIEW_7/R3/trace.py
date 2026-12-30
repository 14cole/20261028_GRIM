"""Trace the two development mirrors to individual launch footprints and descendants."""
from collections import namedtuple
import sys
import pandas as pd
from unittest.mock import patch
from cases import *
from trial import m,old,settings,body,HERE,all_sides
from GRIM_Backend.geometry.surface import TriangleSurface

# The application sends the same tuple through take, split, replace and concatenate.
# Add an integer label carried through those four operations. No field uses this label.
class Label(namedtuple('Rows', (*m._Tubes._fields,'origin'))):
    __slots__=()
    def __new__(cls,*args):
        if len(args)==len(cls._fields)-1:
            args=(*args,np.arange(len(args[0])))
        return super().__new__(cls,*args)
    take=m._Tubes.take
    split=m._Tubes.split

def md(k):
    return np.round(k,11).tolist()

def signature(face,corner):
    return (int(face),*sorted(tuple(x) for x in md(corner)))

def launch(b,az,sign):
    g=b._bounces
    d,P=old.radar_frame_basis([az%360],[EL],90.)
    look,v,h=d[0],*[x[0] for x in m._pol_unit_vectors(d)]
    k=2*np.pi*5e9/m.C0
    ids=np.flatnonzero(g.shape.normals[g.owner]@look>1e-6)
    scale=np.array([1.,sign,1.]) # solver axes, CAD x maps to axis y
    corners=g.corners[ids]*scale
    signatures=[signature(f,c) for f,c in zip(g.owner[ids],corners)]
    assert len(set(signatures))==len(ids)
    fields=np.zeros((len(ids),2),complex)
    events=[]
    next_call=g._next
    radiate=g._radiate
    combine=m._phase_sums
    def tracked(tubes,look,impedance,cancel):
        result=next_call(tubes,look,impedance,cancel)
        source,land,size,bend,fan=result
        if not len(source):return result
        step=int(sys._getframe(1).f_locals['bounce'])
        lit=g._clear(tubes.point[source],tubes.face[source],look,None) if not step and (tubes.halvings==m._HALVINGS).all() else np.ones(len(source),bool)
        plane=g.shape.normals[land.face]
        change=g._skin(land.face,land.point,land.steps)[1]
        s,t,n=map(all_sides,(land.steps,land.turns,change))
        dot=lambda a,b:(a*b).sum(-1)
        bends=.5*abs(dot(s,t)+dot(s,n)*dot(plane,look-land.ray)[:,None])
        fans=abs(dot(t,plane[:,None])/dot(land.ray,plane)[:,None])
        stop=2.**np.floor(np.log2(m._MAX_BEND/np.maximum(bend,1e-300)))
        split=((k>stop)|(fan>m._MAX_FAN))&(land.halvings>0)
        for j in np.flatnonzero(lit):
            source_index=source[j]
            root=land.origin[j]
            pt=tubes.point[source_index]*scale
            arrived=land.point[j]*scale
            events.append(dict(key=signatures[root],stage=step+1,halves=m._HALVINGS-land.halvings[j],
                owner=tubes.face[source_index],target=land.face[j],piece=ids[root],piece_row=root,
                x=pt[0],y=pt[1],z=pt[2],hit_x=arrived[0],hit_y=arrived[1],hit_z=arrived[2],
                bend_u=bends[j,0],bend_v=bends[j,1],bend_w=bends[j,2],bend_limit=stop[j],
                fan_u=fans[j,0],fan_v=fans[j,1],fan_w=fans[j,2],split=int(split[j])))
        return result
    def incoming(field,look,kvec,order,receive,impedance,tubes,size,cancel):
        def sum_parts(ends,kvec,weight,*args):
            phase=m._phase_integral(*(k*ends))
            z=(-.5j/np.pi*k*phase)[:,None,None]*weight[:,0]
            projected=np.einsum('ai,nab,bi->ni',P[0],z,P[0])
            np.add.at(fields,tubes.origin,projected)
            return combine(ends,kvec,weight,*args)
        with patch.object(m,'_phase_sums',sum_parts):
            return radiate(field,look,kvec,order,receive,impedance,tubes,size,cancel)
    with patch.object(m,'_Tubes',Label),patch.object(g,'_next',tracked),patch.object(g,'_radiate',incoming):
        out=g.field(look,np.array([k]),v,h,None)[0][0]
    total=np.einsum('ai,ab,bi->i',P[0],out,P[0])
    np.testing.assert_allclose(fields.sum(0),total,rtol=0,atol=1e-12)
    np.testing.assert_allclose(out,g.field(look,np.array([k]),v,h,None)[0][0],rtol=0,atol=1e-12)
    return {s:(ids[j],fields[j]) for j,s in enumerate(signatures)},events,total

def joint(b,sign):
    # Capture the exact pre-refinement triangles. Face numbers are zero-based after mesh setup.
    g=b._bounces
    part=np.flatnonzero(~g.shape.free & (g.shape.area>0))
    longest=max(g.shape.extent/m._TUBES_ACROSS,np.sqrt(4.*g.shape.area[part].sum()/m._MAX_TUBES))
    corners,owner=old.ties.split(g.shape.triangles[part],part,longest)
    on=g._at_joint(corners,g.shape.normals[owner],None)
    results={}
    for idx in np.flatnonzero((owner==28)|(owner==760)):
        test=7 if owner[idx]==28 else 735
        mid=corners[idx].mean(0)
        rad=np.linalg.norm(corners[idx]-mid,axis=1).max()
        dist=np.sqrt(TriangleSurface._closest_on_triangles(mid[None],g.shape.triangles[[test]])[0][0])
        if abs(dist-rad)<1e-12:
            key=signature(owner[idx],corners[idx]*[1,sign,1])
            results[key]=dict(piece_before_refinement=idx,owner=owner[idx],neighbor=test,
                         distance_m=dist,radius_m=rad,gap_m=dist-rad,margin_m=64*np.finfo(float).eps*g.shape.extent,refine=int(on[idx]))
    return results

def run():
    roots=[];rays=[];joints=[];checks=[]
    for case,az,pol in [(1057,161.,0),(1043,213.,1)]:
        t=old.fixture(case)[0]
        for method in ('quartered','combined'):
            data={};events={};shifts={};nears={}
            with settings(method):
                for label,sign,direction in [('base',1,az),('mirror',-1,180-az)]:
                    b=body(t*[sign,1,1],method)
                    data[label],events[label],shifts[label]=launch(b,direction,sign)
                    if case==1057:nears[label]=joint(b,sign)
                    del b
            common=set(data['base'])&set(data['mirror'])
            both=sorted(set(data['base'])|set(data['mirror']))
            ids={s:j for j,s in enumerate(both)}
            for key in both:
                base,z=data['base'].get(key,(-1,np.zeros(2,complex)))
                mirror,w=data['mirror'].get(key,(-1,np.zeros(2,complex)))
                if not (z.any() or w.any() or key not in common):continue
                row=dict(case=case,method=method,root=ids[key],owner=key[0],base_piece=base,mirror_piece=mirror)
                for j,channel in enumerate(['VV','HH']):
                    row.update({channel+'_base_re_m':z[j].real,channel+'_base_im_m':z[j].imag,
                        channel+'_mirror_re_m':w[j].real,channel+'_mirror_im_m':w[j].imag,
                        channel+'_shift_m':abs(w[j]-z[j])})
                roots.append(row)
            for label in events:
                for row in events[label]:
                    key=row.pop('key')
                    rays.append(dict(case=case,method=method,root=ids[key],transform=label,**row))
            if case==1057:
                for key in sorted(set(nears['base'])&set(nears['mirror'])):
                    for label in nears:
                        joints.append(dict(method=method,transform=label,**nears[label][key]))
            for j,channel in enumerate(['VV','HH']):
                distinct=sum((data['mirror'][key][1][j]-data['base'][key][1][j]) for key in common)
                change=shifts['mirror'][j]-shifts['base'][j]
                checks.append(dict(case=case,method=method,az_deg=az,el_deg=EL,GHz=5,pol=channel,
                    base_launches=len(data['base']),mirror_launches=len(data['mirror']),matched=len(common),
                    base_re_m=shifts['base'][j].real,base_im_m=shifts['base'][j].imag,
                    mirror_re_m=shifts['mirror'][j].real,mirror_im_m=shifts['mirror'][j].imag,
                    shift_m=abs(change),matched_shift_m=abs(distinct),unmatched_shift_m=abs(change-distinct)))
    a=pd.DataFrame(roots)
    v=pd.DataFrame(rays)
    v.to_csv(HERE/'rays.csv.gz',index=False,compression=dict(method='gzip',compresslevel=5,mtime=0))
    a.to_csv(HERE/'footprints.csv',index=False)
    pd.DataFrame(joints).to_csv(HERE/'junction.csv',index=False)
    pd.DataFrame(checks).to_csv(HERE/'conservation.csv',index=False)
    print(pd.DataFrame(checks).to_string(index=False))

if __name__=='__main__':run()
