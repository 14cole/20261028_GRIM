"""Independent controller replay and physical gap-mesh interventions, in metres."""
from pathlib import Path
import argparse,json,sys,os,resource,time
import numpy as np

root=Path(__file__).resolve().parent
angles=np.arange(0.,360.,2.)
ghz=5.
lam=299792458e-9/ghz
gap=.0004
offset=np.array([.0172,-.0091])
# Clockwise exterior loops for GHOST; only the two horizontal inward-facing runs overlap.
loops=[offset+np.array([[0.,.012],[.034,.012],[.034,0.],[0.,0.]]),
       offset+np.array([[.004,.026],[.044,.026],[.044,.0124],[.004,.0124]])]
def generate(degree,ppw,depth,ratio,cap):
    result=[]
    for idx,poly in enumerate(loops):
        segments=[]
        for j,(a,b) in enumerate(zip(poly,np.roll(poly,-1,axis=0))):
            face=(idx,j) in [(0,0),(1,2)]
            knots=[0.,1.]
            if face:
                projected=offset[0]+(.004 if idx==0 else .034)
                knots.insert(1,(projected-a[0])/(b[0]-a[0]))
            for lo,hi in zip(knots[:-1],knots[1:]):
                total=(hi-lo)*np.linalg.norm(b-a)
                ns=max(1,int(np.ceil(total/min(lam/ppw,cap*gap if face else np.inf))))
                fractions=list(np.arange(ns)/ns)
                for d in range(1,depth+1):
                    e=ratio**d/ns
                    if e*total>=6e-8: fractions.extend([e,1.-e])
                segments += [a+(b-a)*(lo+(hi-lo)*s) for s in sorted(set(fractions))]
        result.append(np.array(segments))
    return result

def text(polys):
    lines=['Title: offset twin 5 GHz in metres']
    for idx,p in enumerate(polys):
        lines.extend([f'Segment: PEC{idx} 2','properties: 2 1 0 0 0'])
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            lines.append(' '.join(f'{v:.17g}' for v in [*a,*b]))
    return '\n'.join([*lines,'IBCS_Resistances:','','Dielectrics:',''])

def segments(literal):
    out=[];active=None
    for line in literal.splitlines():
        parts=line.split()
        if line.lower().startswith('properties:'):
            if int(parts[1])!=2 or int(parts[2])!=1:raise ValueError(line)
            active=line
        if len(parts)!=4 or not active:continue
        try: coords=np.array(list(map(float,parts))).reshape(2,2)
        except ValueError:continue
        out.append(coords)
    return out

def facepos(a,b):
    if abs(a[1]-b[1])>1e-11:return None
    for y,x in [(.012,.004),(.0124,.034)]:
        if abs(a[1]-offset[1]-y)<1e-11:return offset[0]+x
    return None

def modify(literal,align,cap):
    lines=[]
    for line in literal.splitlines():
        try:a,b=np.array(list(map(float,line.split()))).reshape(2,2)
        except ValueError:
            lines.append(line);continue
        x=facepos(a,b)
        if x is None:
            lines.append(line);continue
        ts=[0.,1.]; s=(x-a[0])/(b[0]-a[0])
        if align and 1e-10<s<1.-1e-10: ts.insert(1,s)
        for t,u in zip(ts[:-1],ts[1:]):
            n=max(1,int(np.ceil(np.linalg.norm(b-a)*(u-t)/(gap*cap)-1e-10))) if cap else 1
            fractions=np.linspace(t,u,n+1)
            for v,w in zip(fractions,fractions[1:]):
                pts=[*(a+(b-a)*v),*(a+(b-a)*w)]
                lines.append(' '.join('%.17g'%coord for coord in pts))
    return '\n'.join(lines)+'\n'

def metrics(lit):
    edges=segments(lit); faces=[]
    x0,x1=offset[0]+.004,offset[0]+.034
    for a,b in edges:
        x=facepos(a,b)
        if x is not None and max(0,min(x1,max(a[0],b[0]))-max(x0,min(a[0],b[0])))>1.e-14:
            faces.append((a,b,x))
    h=max(np.linalg.norm(a-b) for a,b,_ in faces)
    return dict(geometry_panel_count=len(edges),max_facing_element_mm=h*1e3,max_h_over_gap=h/gap,
                near_face_panels_overlapping=len(faces),spacing_if_equispaced_P3_mm=h*1e3/3,
                max_opposing_tip_distance_to_nearest_node_mm=1e3*max(min(abs(v[0]-x) for a,b,xt in faces if xt==x for v in [a,b]) for x in [x0,x1]))
def ghost(lit,p):
    grim=Path(os.environ.get('GRIM_ROOT',root.parent/'main')).resolve()
    sys.path.insert(0,str(grim/'tools/GHOST'))
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    snap=build_geometry_snapshot(*parse_geometry(lit))
    with cpu_allocation_scope(1):
        r=solve_monostatic_rcs_2d(snap,[ghz],angles.tolist(),geometry_units='meters',strict_quality_gate=True,compute_condition_number=True,
        execution_options=dict(mesh_strategy='global',basis_order=p,factorization='dense',mesh_grading=False,assembly_threads=1,blas_threads=1,rhs_compression='off',angle_batch_size=256))
    meta={k:r['metadata'].get(k) for k in ['quality_gate','dense_largest_system','panel_count','condition_est_max','residual_norm_max']}
    fs={p:np.array([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in r['co_solved_samples'][l]]) for p,l in [('TE','VV'),('TM','HH')]}
    return fs,meta

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('name');ap.add_argument('--degree',type=int,default=3);ap.add_argument('--ppw',type=float,default=16);ap.add_argument('--depth',type=int,default=10);ap.add_argument('--ratio',type=float,default=.53);ap.add_argument('--cap',type=float,default=0);ap.add_argument('--align',action='store_true');ap.add_argument('--literal',type=Path)
    a=ap.parse_args();dest=root/'results'/a.name;dest.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    if a.literal:
        lit=a.literal.read_text()
        if a.align or a.cap: lit=modify(lit,a.align,a.cap)
    else:
        lit=text(generate(a.degree,a.ppw,a.depth,a.ratio,a.cap))
    (dest/'input.geo').write_text(lit)
    meta=metrics(lit)
    try:
        fs,extra=ghost(lit,a.degree);meta.update(extra)
        np.savez_compressed(dest/'fields.npz',angles=angles,**fs)
    except Exception as exc:
        meta['failure']=str(exc);raise
    finally:
        meta.update(from_read_to_export_s=time.monotonic()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,degree=a.degree)
        (dest/'record.json').write_text(json.dumps(meta,indent=2,default=str)+'\n')
        print(a.name,meta.get('panel_count'),meta.get('max_h_over_gap'),meta.get('from_read_to_export_s'),flush=True)
if __name__=='__main__':main()
