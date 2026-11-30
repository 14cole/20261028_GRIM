"""Geometry-only controls, including matched positions and numerical re-encoding invariance."""
from pathlib import Path
import json
from math import radians,cos,sin
import numpy as np
from facing import plan_geometry, read_edges

ROOT = Path(__file__).resolve().parent
OUT = ROOT/'controls'
A=np.array([[-.06,-.02],[-.00015,-.02],[-.00015,.02],[-.06,.02]])
B=np.array([[.00015,-.015],[.05,-.015],[.05,.025],[.00015,.025]])

def write_geo(polys, reverse=False, shuffle=False, split=1):
    lines=['Title: faces only']
    for i,p in enumerate(polys):
        if reverse: p=p[::-1]
        rows=[]
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            v=[a]+[a+(b-a)*i/split for i in range(1,split)]+[b]
            rows.extend([(x,y) for x,y in zip(v,v[1:])])
        if shuffle:
            r=np.random.default_rng(15+i);r.shuffle(rows);rows=[(y,x) if k%2==1 else (x,y) for k,(x,y) in enumerate(rows)]
        lines += [f'Segment: component {chr(65+i)}','properties: 2 -20 0 0 0']; lines+=[' '.join(f'{z:.17g}' for z in (*x,*y)) for x,y in rows]
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',''])

def hausdorff(x,y):
    if len(x)==len(y)==0:return 0.
    x=np.asarray(x);y=np.asarray(y);d=np.linalg.norm(x[:,None,:]-y[None,:,:],axis=2)
    return float(max(d.min(axis=0).max(),d.min(axis=1).max()))

def coords(text):return [a for a,b in read_edges(text)[1]]
def rot(deg):
    a=radians(deg);return np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])

def main():
    report={}; anchor_truth=np.array([[ .00015,.02],[-.00015,-.015]])
    orig=(OUT/'twin.geo').read_text();baseline,diag=plan_geometry(orig,4.4)
    origin=[list(p) for p in coords(baseline)]
    for label,poly,reverse,shuffle,split,mr,add in [
        ('literal twin',[A,B],False,False,1,0,[0,0]),
        ('reordered reversed split7',[B,A],True,True,7,0,[0,0]),
        ('rotated 39deg and translated',[B,A],False,True,5,39,[.31,-.24]),
        ('reversed rotated 141deg',[A,B],True,False,3,141,[-.01,.082]),
        ('translated 10m',[A,B],False,True,1,0,[10.,2.5])]:
        r=rot(mr); add=np.array(add); text=write_geo([v@r+add for v in poly],reverse,shuffle,split)
        mesh,m=plan_geometry(text,4.4); anchors=[a['point'] for a in m['anchors']]
        assert m['physical_sides']==8 and len(m['pairs'])==1 and len(anchors)==2 and len(coords(mesh))==len(origin),(label,m)
        err1=hausdorff(anchors,anchor_truth@r+add); err2=hausdorff(coords(mesh),np.array(origin)@r+add)
        assert max(err1,err2)<6e-14,(label,err1,err2)
        assert abs(m['pairs'][0]['overlap_m']-.035)<4e-14
        report[label]=dict(primitives=m['input_primitives'],physical_sides=m['physical_sides'],panels=m['submitted_panels'],anchor_error_m=err1,mesh_error_m=err2)
    def case(name,poly,**options):
        text=write_geo(poly); mesh,m=plan_geometry(text,4.4,**options)
        (OUT/(name+'.geo')).write_text(text);report[name]=dict(pairs=m['pairs'],num_anchors=len(m['anchors']),panels=m['submitted_panels']);return m
    old_ungraded,un=plan_geometry(orig,4.4,use_projections=False)
    assert un['submitted_panels']<diag['submitted_panels'] and hausdorff(coords(old_ungraded),origin)>1e-4
    report['unaligned control']=dict(panels=un['submitted_panels'],true_anchors=[list(x) for x in anchor_truth]);
    asym=[np.array([[-.023,-.007],[0,-.008],[0,.015],[-.018,.011]]),np.array([[.0007,-.011],[.0227,-.009],[.0287,.012],[.0007,.008]])]
    m=case('asymmetric700um',asym);assert len(m['pairs'])==1 and len(m['anchors'])==2 and hausdorff([z['point'] for z in m['anchors']],[[.0007,-.008],[0,.008]])<1e-15
    pivot=np.array([.00015,.005]); tilted=(B-pivot)@rot(1)+pivot+np.array([.00022,0]);m=case('nearly_parallel',[A,tilted]);assert len(m['pairs'])==1 and len(m['anchors'])==2
    for z in m['anchors']:
        assert .0001<z['distance_m']<.001 and abs(np.linalg.norm(np.array(z['point'])-z['source'])-z['distance_m'])<1e-14
    smallA=A*np.array([1,.1]);smallB=B*np.array([1,.1]);pivot=np.array([.00015,.0005]);tilted=(smallB-pivot)@rot(6.5)+pivot+np.array([.00020,0]); assert not case('outside_angle',[smallA,tilted])['pairs'];assert len(case('wider_angle',[smallA,tilted],max_angle_deg=8)['pairs'])==1
    assert not case('far_gap',[A,B+[.001,0]])['pairs'];assert not case('ends_only',[A,B+[0,.035]])['pairs'];assert not case('one_body',[A])['pairs']
    m=case('aligned_ends',[A,B-[0,.005]]);assert len(m['pairs'])==1 and not m['anchors']
    blocker=np.array([[-.000045,.002],[.000045,.002],[.000045,.004],[-.000045,.004]])
    m=case('partial_occlusion',[A,blocker,B]);idpairs={tuple(sorted([p['sides'][0][0],p['sides'][1][0]])) for p in m['pairs']}; assert idpairs=={(0,1),(1,2)},idpairs
    bentA=np.vstack([A[:2],[A[1,0]-.000003,0],A[2:]]);m=case('true_bend',[bentA,B]);assert m['physical_sides']==9
    taper=(B-pivot)@rot(.75)+pivot+np.array([.00079,0]);m=case('partial_length_exceeds_gap',[A,taper]);assert not m['pairs']
    y=np.linspace(-.02,.02,501); x=A[1,0]-1e-11*(1-(y/.02)**2)
    bowed=np.vstack([A[0],np.column_stack([x,y]),A[3]])
    for name,poly in [('aggregate_noncollinearity',[bowed,B]),('nested',[np.array([[-1,-1],[1,-1],[1,1],[-1,1]]),A]),('crossing',[A,B- [.0006,0]]),('self_intersect',[A[[0,2,1,3]]])]:
        try:case(name,poly)
        except ValueError as e:report[name]=dict(refusal=str(e))
        else:raise AssertionError(name)
    for name,text in [('open',write_geo([A]).replace(next(z for z in write_geo([A]).splitlines() if z.startswith('-0.059')), '')),('dielectric',orig.replace('properties: 2','properties: 3')),('ibc',orig.replace('properties: 2 -20 0','properties: 2 -20 1'))]:
        try:plan_geometry(text,4.4)
        except ValueError as e:report[name]=dict(refusal=str(e))
        else:raise AssertionError(name)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
