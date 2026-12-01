"""Run Claude's placement on the stock airfoil, with exact conservative AABB pruning."""
import argparse
import hashlib
import inspect
import json
import os
from pathlib import Path
import sys
import time
import numpy as np

root=Path(__file__).resolve().parent
ap=argparse.ArgumentParser()
ap.add_argument('survey',type=Path)
ap.add_argument('main',type=Path)
ap.add_argument('--validate',action='store_true')
ap.add_argument('--freq',type=float)
ap.add_argument('--ppw',type=int,default=5)
ap.add_argument('--depth',type=int,default=8)
ap.add_argument('--out',type=Path,required=True)
ap.add_argument('--write-geo',type=Path,help='optionally save the exact fixed-panel .geo, in metres')
args=ap.parse_args()
sys.path.insert(0,str(args.survey.resolve()))
sys.path.insert(0,str(args.main.resolve()/'tools/GHOST'))
import multi
original=multi.place
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.options import execution_scope
from ghost_backend.twod import solver
from ghost_backend.twod.formulations.regions import build_layout

def read_stock(path):
    text=path.read_bytes().decode('utf-8-sig')
    title=None;name=None;chains=[];attrs=[];media={};mode=''
    for line in text.splitlines():
        words=line.split()
        if not words:continue
        key=words[0].lower()
        if key=='title:':title=line;continue
        if key=='segment:':name=line;continue
        if key=='properties:':
            typ,_,ibc,pos,neg=map(int,words[1:6]);assert ibc==0
            side={2:(0,-1),3:(0,pos),4:(pos,-1),5:(pos,neg)}[typ]
            chains.append(([],*side));attrs.append((name,typ,ibc,pos,neg));mode='coordinates'
        elif key in ('ibcs:','ibcs_resistances:','dielectrics:'):mode=key
        elif mode=='coordinates':
            a,b=np.asarray(list(map(float,words))).reshape(2,2)*.0254
            last=chains[-1][0]
            if last:np.testing.assert_array_equal(last[-1],a)
            else:last.append(a)
            last.append(b)
        elif mode=='dielectrics:':
            i,er,ei,mr,mi=map(float,words);media[int(i)]=(complex(er,ei),complex(mr,mi))
        else:raise ValueError(line)
    assert len(chains)==19 and sum(len(p)-1 for p,*_ in chains)==350 and len(media)==2
    return title,attrs,chains,media

def calculate(chains,media,ghz,depth,hw,selected=None):
    edges=[(a,b,l,r,i) for i,(pts,l,r) in enumerate(chains) for a,b in zip(pts[:-1],pts[1:])]
    ab=np.array([edge[:2] for edge in edges])
    verts=np.unique(np.round(ab.reshape(-1,2),12),axis=0)
    exlo=ab.min(axis=1);exhi=ab.max(axis=1)
    wave=multi.C0/(ghz*1e9)
    idx=lambda r:1 if r<=0 else abs(np.sqrt(complex(media[r][0])*complex(media[r][1])))
    out=[[],[],[],[],{},[]];rec=out[4];rec.update(projections=0,facing_bisections=0)
    details=[]
    for ie,(a,b,left,right,chain) in enumerate(edges):
        if selected is not None and ie not in selected:continue
        L=np.linalg.norm(b-a);unit=(b-a)/L
        n=max(1,int(np.ceil(L/(hw*wave/max(idx(left),idx(right))))));piece=L/n
        grade=piece*.5**np.arange(1,depth+1)
        parts=[np.arange(n+1)*piece,grade,L-grade]
        def merged():
            s=np.unique(np.concatenate(parts));s=s[np.r_[True,np.diff(s)>1e-9]];s[-1]=L
            return s
        nbase=len(merged())-1
        # Do these scalar operations in the original order, including endpoint projection.
        for v in verts:
            foot=float(np.dot(v-a,unit));dist=float(np.linalg.norm(v-a-foot*unit))
            if 1e-12<dist<.5*piece and 1e-9*L<foot<L*(1-1e-9):
                max_level=int(np.ceil(np.log2(piece/dist)))+2
                g=piece*.5**np.arange(1,max_level+1);xs=np.r_[foot,foot-g,foot+g]
                parts.append(xs[(xs>0)&(xs<L)]);rec['projections']+=1
        s=merged()
        shared=np.min(np.linalg.norm(ab-a,axis=2),axis=1)<=1e-12
        shared|=np.min(np.linalg.norm(ab-b,axis=2),axis=1)<=1e-12
        initial=len(out[0])
        def emit(s0,s1,level):
            p,q=a+s0*unit,a+s1*unit
            if level<12:
                # Any other segment at Euclidean distance < h/2 must overlap this
                # axis-aligned h/2 enlargement in both dimensions. Include touching
                # and crossing segments (g=0 suppresses refinement in the source).
                h=.5*(s1-s0)+1e-15
                candidates=np.flatnonzero((~shared)&np.all(exlo<=np.maximum(p,q)+h,axis=1)
                                          &np.all(exhi>=np.minimum(p,q)-h,axis=1))
                g=min((multi._segdist(p,q,*ab[j]) for j in candidates),default=np.inf)
                if s1-s0>2*g and g>0:
                    rec['facing_bisections']+=1;mid=.5*(s0+s1)
                    emit(s0,mid,level+1);emit(mid,s1,level+1);return
            out[0].append(p);out[1].append(q);out[2].append(left);out[3].append(right);out[5].append(chain)
        for s0,s1 in zip(s[:-1],s[1:]):emit(s0,s1,0)
        details.append(dict(edge=ie,base=n,endpoint_graded=nbase,after_projection=len(s)-1,final=len(out[0])-initial))
    return tuple(v if isinstance(v,dict) else np.asarray(v) for v in out),details

def serialize(title,attrs,media,res):
    st,en,_,_,_,chain=res
    lines=[title]
    for i,(name,typ,ibc,pos,neg) in enumerate(attrs):
        lines.extend([name,f'properties: {typ} 1 {ibc} {pos} {neg}'])
        lines.extend(' '.join(format(v,'.17g') for v in [*a,*b]) for a,b in zip(st[chain==i],en[chain==i]))
    lines.extend(['ibcs:','dielectrics:'])
    lines.extend(f'{k} {e.real:.17g} {e.imag:.17g} {m.real:.17g} {m.imag:.17g}' for k,(e,m) in media.items())
    return '\n'.join(lines)+'\n'

def layouts(text,ghz,scale=1,coarsening=None):
    ss=build_geometry_snapshot(*parse_geometry(text))
    if coarsening is not None:ss['_2d_hp_coarsening']=coarsening
    mats=solver.MaterialLibrary.from_entries(ss['ibcs'],ss['dielectrics'],base_dir=None)
    wave,_,_=solver._mesh_wavelength_for_snapshot(ss,mats,ghz)
    k=2*np.pi*ghz*1e9/multi.C0
    with execution_scope(dict(basis_order=3,mesh_grading=coarsening is not None,mesh_strategy='global')):
        panels=solver._build_panels(ss,scale,wave,max_panels=30000,materials=mats,frequencies_ghz=[ghz])
        nums={}
        for pol in ('TE','TM'):
            prev=solver._build_coupled_panel_info(panels,mats,ghz,pol,k)
            mesh,_=solver._build_linear_mesh_interface_aware(panels,prev,polarization=pol)
            infos=solver._build_linear_coupled_infos(mesh,mats,ghz,pol,k)
            nums[pol]=build_layout(mesh,infos,pol)['n_dof']
    return dict(panels=len(panels),unknowns=nums)
title,attrs,chains,media=read_stock(root/'airfoil.geo')
if args.validate:
    import bodies
    checks=[]
    for name,model,f,h,d in [('tri',bodies.tri,3,1/8,12),('oblique',bodies.oblique,4.578472,1/5,8),('held',bodies.held,3,1/5,8)]:
        c,m=model()
        expected=original(c,m,f,d,True,h)
        observed,details=calculate(c,m,f,d,h)
        for x,y in zip(expected,observed):
            if isinstance(x,dict):assert x==y
            else:np.testing.assert_array_equal(x,y)
        checks.append(dict(input=name,panels=len(observed[0]),**observed[4]))
    # Limit only the set of target edges. The upstream implementation still
    # considers every geometry vertex and every other edge when deciding splits.
    indices={0,10,80,171,250,342}
    source=inspect.getsource(original)
    needle='for ie, (a, b, left, right, ic) in enumerate(edges):'
    assert source.count(needle)==1
    ns={**multi.__dict__,'indices':indices}
    exec(source.replace(needle,needle+'\n        if ie not in indices: continue'),ns)
    for f,h,d in ((1,1/5,8),(15,1/8,12)):
        raw=ns['place'](chains,media,f,d,True,h)
        x,_=calculate(chains,media,f,d,h,indices)
        for v,w in zip(raw,x):
            if isinstance(v,dict):assert v==w
            else:np.testing.assert_array_equal(v,w)
        checks.append(dict(input='stock',GHz=f,indices=sorted(indices),panels=len(x[0]),**x[4]))
    record=dict(checks=checks)
else:
    tic=time.perf_counter()
    res,rows=calculate(chains,media,args.freq,args.depth,1/args.ppw)
    seconds=time.perf_counter()-tic
    geo=serialize(title,attrs,media,res)
    if args.write_geo:args.write_geo.write_bytes(geo.encode())
    summary={k:sum(row[k] for row in rows) for k in ('base','endpoint_graded','after_projection','final')}
    rec=dict(input_sha256=hashlib.sha256((root/'airfoil.geo').read_bytes()).hexdigest(),fixed_geometry_sha256=hashlib.sha256(geo.encode()).hexdigest(),
             GHz=args.freq,density=args.ppw,depth=args.depth,counts=summary,additions=res[4],
             preflight_excluding_layout_s=seconds,stock_edge_count=len(rows),edges=rows)
    print('counts',summary,flush=True)
    try:rec['rule_native_layout']=layouts(geo,args.freq)
    except Exception as ex:rec['rule_native_refusal']=f'{type(ex).__name__}: {ex}'
    rec['shipping_coarsening_eight_comparison']=layouts((root/'airfoil.geo').read_text(),args.freq,.0254,8)
    record=rec
args.out.parent.mkdir(parents=True,exist_ok=True)
args.out.write_text(json.dumps(record,indent=2)+'\n')
print({k:v for k,v in record.items() if k!='edges'},flush=True)
