"""Leading static transmission exponents of the literal incident rays at each .geo branch."""
import argparse, hashlib, json, math, sys
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch
import numpy as np
from scipy import linalg

PI=np.pi
PEC=-1

def read_literal(path):
    rays=defaultdict(list); mats={0:(1+0j,1+0j)}; section=''
    for line in path.read_text().splitlines():
        line=line.strip()
        if not line: continue
        if ':' in line:
            label,data=line.split(':',1); label=label.lower()
            if label=='segment': name=data.strip(); section='edges'
            if label=='properties': typ,n,ibc,p,m=map(int,data.split()); assert ibc==0
            if label=='ibcs':section='ibcs'
            if label=='dielectrics':section='materials'
        elif section=='edges':
            x,y,X,Y=map(float,line.split())
            # Medium on left/right of the literal drawing direction, independently of mesher.
            side={2:(0,PEC),3:(0,p),4:(p,PEC),5:(p,m)}[typ]
            for a,b,ccw,cw in [((x,y),(X,Y),*side),((X,Y),(x,y),*side[::-1])]:
                angle=math.atan2(b[1]-a[1],b[0]-a[0])%(2*PI)
                rays[a].append((angle,ccw,cw,name,typ))
        elif section=='materials':
            j,er,ei,mr,mi=line.split();mats[int(j)]=(complex(float(er),float(ei)),complex(float(mr),float(mi)))
    junctions={}
    for point,edges in rays.items():
        if len(edges)<3: continue
        edges.sort(); wedges=[]
        for i,(ang,ccw,_,name,typ) in enumerate(edges):
            nxt=edges[(i+1)%len(edges)]
            assert ccw==nxt[2],(point,name,nxt[3],ccw,nxt[2])
            wedges.append(((nxt[0]-ang)%(2*PI),ccw))
        assert abs(sum(t for t,_ in wedges)-2*PI)<1e-12
        wall=any(m==PEC for _,m in wedges)
        if wall:
            i=next(i for i,(_,m) in enumerate(wedges) if m==PEC)
            wedges=wedges[i+1:]+wedges[:i]
        junctions[point]=(edges,wedges,wall)
    return junctions,mats

def residual(z,sectors,walled,pol):
    P=np.eye(2,dtype=complex)
    for theta,b in sectors:
        c,s=np.cos(z*theta),np.sin(z*theta)
        P=np.array([[c,s/b],[-b*s,c]])@P
    if not walled: return np.trace(P)-2
    return P[(1,0) if pol=='TE' else (0,1)]

def angular_fem(sectors,walled,pol,per_circle):
    # Linear finite elements fit to each material interface; identify endpoints for
    # a periodic air/material transmission junction. Generalized eigenvalues ν².
    ns=[max(2,round(theta*per_circle/(2*PI))) for theta,_ in sectors]
    total=sum(ns); size=total+int(walled); a=np.zeros((size,size),complex); b=np.zeros_like(a)
    offset=0
    for (theta,beta),n in zip(sectors,ns):
        h=theta/n
        for i in range(offset,offset+n):
            j=i+1 if walled else (i+1)%size
            ids=np.ix_([i,j],[i,j])
            a[ids]+=beta/h*np.array([[1,-1],[-1,1]])
            b[ids]+=beta*h/6*np.array([[2,1],[1,2]])
        offset+=n
    if walled and pol=='TM': a,b=a[1:-1,1:-1],b[1:-1,1:-1]
    lam=linalg.eigvals(a,b,check_finite=False)
    nu=np.sqrt(lam)
    nonzero=nu[(nu.real>.02)& (np.abs(nu.imag)<1.)]
    return sorted(nonzero,key=lambda z:z.real)[:3]

def compute(sectors,walled,pol):
    nu1=angular_fem(sectors,walled,pol,100)[0]
    nu2=angular_fem(sectors,walled,pol,200)[0]
    nu=complex(nu2)
    for _ in range(40):
        val=residual(nu,sectors,walled,pol)
        der=(residual(nu+1e-6,sectors,walled,pol)-residual(nu-1e-6,sectors,walled,pol))/2e-6
        if abs(der)<1e-12 or abs(val)<1e-17: break
        step=val/der; nu-=step
        if abs(step)<5e-14: break
    res=abs(residual(nu,sectors,walled,pol))
    assert res<1e-8 and abs(nu2-nu)<.0004 and abs(nu1-nu2)<.0012,(nu,nu1,nu2,res)
    return nu,nu1,nu2,res

def pair(z):return [float(z.real),float(z.imag)]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('repo',type=Path);p.add_argument('out',type=Path);args=p.parse_args()
    repo=args.repo.resolve();sys.path.insert(0,str(repo/'tools/GHOST'))
    from ghost_backend.twod import geometry as g, solver as solver
    from ghost_backend.twod.adaptive_geometry import protected_vertices
    from ghost_backend.runs.inputs import load_geometry_snapshot
    path=repo/'airfoil.geo'; junctions,mats=read_literal(path)
    snap,base=load_geometry_snapshot(str(path),{})
    ml=g.MaterialLibrary.from_entries(snap['ibcs'],snap['dielectrics'],base)
    freqs=[1.,2.,5.,10.,15.,18.]
    for f in freqs:
        for m,z in mats.items(): np.testing.assert_allclose(ml.get_medium(m,f),z,atol=0,rtol=0)
    hp_guard=protected_vertices(snap,.0254)
    rows=[]
    for point,(rays,sectors,walled) in sorted(junctions.items()):
        row=dict(coordinates_inch=list(point),rays=[dict(deg=np.rad2deg(a),name=n,kind=t,ccw=m1,cw=m2) for a,m1,m2,n,t in rays],
            hp_protected=bool(hp_guard.at(.0254*np.asarray(point))),walled=walled,field_sectors=[dict(deg=np.rad2deg(t),medium=m) for t,m in sectors],pol={})
        for ist,pol in enumerate(['TE','TM']):
            media=[(t,1/mats[m][ist]) for t,m in sectors]
            nu,low,high,r=compute(media,walled,pol)
            proxy=g._wedge_exponent([(t,abs(beta)) for t,beta in media],walled,pol)
            prox_full=compute([(t,abs(b)) for t,b in media],walled,pol)[0]
            row['pol'][pol]=dict(exponent=pair(nu),static_flux_exponent=pair(nu-1),angular_fem_100=pair(low),
                angular_fem_200=pair(high),transfer_residual=r,magnitude_surrogate_shipping_clipped=proxy,
                magnitude_surrogate_unclipped=pair(prox_full))
        rows.append(row)
    actual={}
    original=g._sharp_vertices
    for freq in freqs:
        log=[]
        def capture(*a,**kw):
            obj=original(*a,**kw);log.append({tuple(p):obj.at(np.array(p)*.0254) for p in sorted(junctions)})
            return obj
        wavelength,*_=g._mesh_wavelength_for_snapshot(snap,ml,freq)
        with patch.object(g,'_sharp_vertices',capture):
            pp=g._build_panels(snap,.0254,wavelength,max_panels=100000,materials=ml,frequencies_ghz=[freq],
                               segment_wavelengths=solver.segment_wavelengths(snap,ml,[freq],.0254,wavelength))
        assert len(log)==1
        def end_lengths(panels):
            out=[]
            for pt in sorted(junctions):
                target=np.asarray(pt)*.0254
                adjacent=[item.length for item in panels if
                          np.linalg.norm(item.p0-target)<1e-10 or np.linalg.norm(item.p1-target)<1e-10]
                assert len(adjacent)==3
                out.append(sorted(adjacent))
            return out
        before=end_lengths(pp)
        def transfer_trial(*args,**kw):
            obj=original(*args,**kw); edges=args[0]
            for row in rows:
                if row['walled']:continue
                coord=.0254*np.array(row['coordinates_inch'])
                ends=[e[3] for e in edges if np.linalg.norm(e[0]-coord)<1e-10 or np.linalg.norm(e[1]-coord)<1e-10]
                assert len(ends)==3
                exponent=min(r['exponent'][0] for r in row['pol'].values())
                if exponent < g.SHARP_GRADING_MAX_EXPONENT:
                    key=obj.welder.lookup(coord)
                    assert key is not None
                    obj[key]=(exponent,max(ends))
            return obj
        with patch.object(g,'_sharp_vertices',transfer_trial):
            trial=g._build_panels(snap,.0254,wavelength,max_panels=100000,materials=ml,frequencies_ghz=[freq],
                               segment_wavelengths=solver.segment_wavelengths(snap,ml,[freq],.0254,wavelength))
        after=end_lengths(trial)
        actual[str(freq)]=dict(panels=len(pp),minimum_wavelength_m=wavelength,
              trial_panels_local_complex_TM_at_two_triples=len(trial),added_panels=len(trial)-len(pp),
              vertices=[dict(coordinates_inch=list(p),sharp_value=log[0][p],
                             shipping_touching_panel_lengths_m=before[i],trial_touching_panel_lengths_m=after[i])
                        for i,p in enumerate(sorted(junctions))])
    known=[]
    for pol in ('TE','TM'):
        for w,b1,b2,name in [(False,1.,1.,'homogeneous periodic full circle'),(True,1.2-0.2j,1.2-0.2j,'homogeneous PEC 270-degree wedge'),(True,.13+.04j,1.,'90/180 degree transmission wedge ending on PEC'),(True,2.7-.4j,1.2+.3j,'90/180 degree transmission wedge reversed contrast')]:
            sectors=[(PI/2,b1),(PI,b2)] if w else [(PI*.37,b1),(PI*1.63,b2)]
            if not w: true=1.
            elif b1==b2:true=2./3.
            else: true=(2/PI)*np.arccos(np.sqrt((b1 if pol=='TE' else b2)/(2*(b1+b2))))
            nu,low,high,r=compute(sectors,w,pol)
            assert abs(nu-true)<1e-8,(nu,true)
            known.append(dict(test=name,pol=pol,analytic=pair(true),computed=pair(nu),error=abs(nu-true)))
    args.out.write_text(json.dumps(dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),materials={str(k):list(map(pair,z)) for k,z in mats.items()},frequency_checks_GHz=freqs,branch_count=len(rows),rows=rows,shipping_specified_global_P1_input_mesh=actual,analytic_controls=known),indent=2)+'\n')
    for row in rows:print(row['coordinates_inch'],row['field_sectors'],[(p,row['pol'][p]['exponent'],row['pol'][p]['magnitude_surrogate_shipping_clipped']) for p in ('TE','TM')])

if __name__=='__main__': main()
