import reference as ref, numpy as np, json, sys
from pathlib import Path
from itertools import product
# cases: f GHz, width and thickness m, active property, N, sheet length, resistance, gap
def cases():
    for p in [4,5,5.8]:
        for gap in [0,1.e-6,50.e-6]:
            for r in [37.67,377]:
                yield 'contact',3,.012,.006,p,0,.034,r,gap
    for kind in ['magnetic','solid']:
        for p,f,n in product([5.8,16],[.01,3,5.1],[0,4]):
            yield kind,f,.024,.012,p,n,0,0,0
    for n in [8,16,32,510,511,512,513]:
        yield 'pec',3,.15,0,1,n,0,0,0
    for i in range(11):
        for n in [39,40,41]:
            yield 'thin',3,.103,.0008+.00001*i,4.8+.1*i,n,0,0,0
    for t in [0.00025,0.0005,0.0009]:
        for p in [1.1,2.5,5.8]:
            yield 'thin',3,.103,t,p,0,0,0,0
    # Include low density positive N and tiny scales
    for w in [.00001,.0001,.001,.01]:
        for n in [1,2,4]:
            yield 'solid',3,w,w/2,5.8,n,0,0,0
def geometry(c,units):
    kind,f,w,h,p,n,L,R,gap=c
    s=1 if units=='meters' else 1/.0254
    g=dict(segments=[],ibcs=[],dielectrics=[])
    def seg(name,props,points):
        pairs=[dict(x1=x*s,y1=y*s,x2=X*s,y2=Y*s) for (x,y),(X,Y) in zip(points,points[1:])]
        g['segments'].append(dict(name=name,seg_type=props[0],properties=list(map(str,props)),point_pairs=pairs))
    line=[(-w/2,0),(w/2,0)]
    if kind=='pec': seg('strip',[2,n,0,0,0],line); return g
    e,m=(1,p) if kind=='magnetic' else (p,1)
    g['dielectrics']=[['1',str(e),'0',str(m),'0']]
    if kind=='thin':
        seg('strip',[1,n,10,0,0],line)
        g['ibcs']=[['10','thin_dielectric',str(h*s),'1']]
    else:
        a,b=w/2,h/2
        seg('box',[3,n,0,1,0],[(-a,-b),(-a,b),(a,b)]+([(a,0)] if L else [])+[(a,-b),(-a,-b)])
        if L:
            seg('fin',[1,0,10,0,0],[(a+gap,0),(a+gap+L,0)])
            g['ibcs']=[['10','constant',str(R),'0',str(R),'0']]
    return g
def angles(c):
    return np.linspace(0,180 if c[0]=='contact' else 90,181)
def reference(c,j,a):
    kind,f,w,h,p,n,L,R,gap=c
    if kind=='thin':
        return ref.slab(f,w,h,p,a,128*j,2*j)
    if kind=='pec':
        return ref.pec(f,w,a,16*j)
    return ref.body(f,w,h,p,a,8*j,4*j,L,R,gap,32*j)
def ghost(c,a,units):
    from ghost_backend.twod import solver as sol
    fields=[]
    orig=sol._finish_certified_2d_pair
    def amp(res):
        return np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in res['samples']])
    def observe(base,fine,policy):
        r=orig(base,fine,policy)
        fields.append(amp(base))
        return r
    sol._finish_certified_2d_pair=observe
    try:
        res=sol.solve_monostatic_rcs_2d_certified_single_polarization(geometry(c,units),[c[1]],a,
            'VV' if c[0]=='magnetic' else 'HH',geometry_units=units,execution_options=dict(assembly_threads=1,blas_threads=1))
    finally: sol._finish_certified_2d_pair=orig
    m=res['metadata'];ad=m.get('adaptive_mesh',{})
    return amp(res),fields[-1] if fields else None,dict(hp=ad.get('used'),steps=[s.get('polynomial_degree') for s in ad.get('steps',[])],
            panels=m.get('panel_count'),cond=m.get('condition_est_max'),gate=m.get('condition_est_gate_value'),
            cert=m['mesh_convergence_certified'],change=m['mesh_convergence'].get('max_abs_db'))
db=lambda z:20*np.log10(abs(z))
def stats(a,v,b,lo,hi):
    peak=max(abs(hi))
    diff=db(v/hi);delta=db(lo/hi)
    i=np.argmax(abs(diff))
    out=dict(angle=float(a[i]),dB=float(diff[i]),level=float(db(hi[i]/peak)),ref_change=float(delta[i]),
        peak_pct=float(100*abs(abs(v[i])-abs(hi[i]))/peak),max_pct=float(100*max(abs(abs(v)-abs(hi)))/peak),
        actual=abs(v[i]),expected=abs(hi[i]),top30=float(max(abs(diff[db(hi/peak)>=-30]))))
    if b is not None: out.update(base_db=float(db(b[i]/hi[i])),pair_db=float(db(v[i]/b[i])))
    return out
if __name__=='__main__':
    cache={}
    for i,c in enumerate(cases()):
        if sys.argv[1:] and str(i) not in sys.argv[1:] and c[0] not in sys.argv[1:]:continue
        a=angles(c); row=dict(i=i,c=c)
        try:
            v,b,meta=ghost(c,a,'inches' if 'inch' in sys.argv else 'meters')
            if 'fault' in sys.argv: v=v*1.01
            key=c[:5]+c[6:]
            if key not in cache:cache[key]=[reference(c,j,a) for j in ([4,8] if 'fine' in sys.argv else [2,4])]
            lo,hi=cache[key]
            row.update(**meta,**stats(a,v,b,lo,hi))
        except Exception as exc:
            if 'debug' in sys.argv:raise
            row.update(error=str(exc)[:250])
        print(json.dumps(row),flush=True)
