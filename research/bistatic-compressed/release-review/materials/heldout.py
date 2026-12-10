"""Seven independent dielectric inclusions, charged from fresh processes. Run using --help."""
import argparse
from contextlib import ExitStack
from itertools import product
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

FREQS=[4.125, 3.375]
ELLIPSES=[(-.067,.044,.020,.012,.3),(.011,.061,.016,.010,.8),(.075,.041,.021,.012,-.27),
          (-.093,-.028,.016,.011,.7),(-.020,.001,.024,.010,-.52),(.049,-.026,.019,.009,.33),
          (-.019,-.065,.023,.014,-.75)]
def fixture():
    text='Title: seven tilted dielectric inclusions\n\n'
    for i,(x,y,a,b,rotation) in enumerate(ELLIPSES,1):
        n=38+2*i
        points=[]
        for j in range(n):
            theta=-2*math.pi*j/n
            u,v=a*math.cos(theta),b*math.sin(theta)
            points.append((x+u*math.cos(rotation)-v*math.sin(rotation),y+u*math.sin(rotation)+v*math.cos(rotation)))
        text+=f'Segment: lens_{i} 3\nproperties: 3 1 0 {i} 0\n'
        text+='\n'.join(' '.join(f'{v:.14g}' for v in (*p,*q)) for p,q in zip(points,points[1:]+points[:1]))+'\n\n'
    text+='IBCS_Resistances:\n\nDielectrics:\n'
    for i in range(1,8):
        text+=f'{i} {2+.27*i:.8g} {-0.03*i:.8g} {1+.025*i:.8g} {-0.006*i:.8g}\n'
    return text

def junction_fixture():
    # Six different lossy regions in a tessellated slab. The interior columns
    # slope, the joining row tilts, and each internal edge appears exactly once.
    nodes=[[(0.,0.),(.033,.001),(.073,-.002),(.109,.001)],
           [(-.002,.026),(.031,.024),(.075,.030),(.108,.032)],
           [(.001,.061),(.037,.059),(.071,.064),(.113,.059)]]
    edges={}
    for row in range(2):
        for col in range(3):
            corners=[(row,col),(row+1,col),(row+1,col+1),(row,col+1)]
            mat=1+row*3+col
            for a,b in zip(corners,corners[1:]+corners[:1]):
                if (b,a) in edges:
                    edges[b,a][1]=mat
                else:
                    edges[a,b]=[mat,None]
    result='Title: six bonded dielectric cells\n\n'
    for i,((a,b),(inner,outer)) in enumerate(edges.items()):
        kind=5 if outer is not None else 3
        pos,neg=(outer,inner) if kind==5 else (inner,0)
        result+=f'Segment: edge_{i} {kind}\nproperties: {kind} 18 0 {pos} {neg}\n'
        line=(*nodes[a[0]][a[1]],*nodes[b[0]][b[1]])
        result+=' '.join(f'{v:.14g}' for v in line)+'\n\n'
    result+='IBCS_Resistances:\n\nDielectrics:\n'
    for i in range(1,7):
        result+=f'{i} {2+.27*i:.8g} {-0.03*i:.8g} {1+.025*i:.8g} {-0.006*i:.8g}\n'
    return result

RADII = [.012, .019, .026, .033, .040, .048]
MEDIA = [(2.3,-.07,1.12,-.025), (4.1,-.15,1.04,-.009), (1.8,-.045,1.21,-.038),
         (3.2,-.11,1.13,-.014), (2.15,-.065,1.33,-.021), (3.75,-.18,1.07,-.012)]
CENTER = (.0185,-.009)
def radial_fixture(sides):
    doc = 'Title: six nested magnetic dielectrics\n\n'
    for i, radius in enumerate(RADII,1):
        count = sides
        # Equal area polygon approximation, oriented with the outward normal to the left.
        chord_radius = radius * math.sqrt((2*math.pi/count) / math.sin(2*math.pi/count))
        pts = [(CENTER[0]+chord_radius*math.cos(-2*math.pi*j/count),
                CENTER[1]+chord_radius*math.sin(-2*math.pi*j/count)) for j in range(count)]
        kind, outside, inside = (3,i,0) if i==len(RADII) else (5,i+1,i)
        doc+=f'Segment: ring_{i} {kind}\nproperties: {kind} 1 0 {outside} {inside}\n'
        doc+='\n'.join(' '.join(f'{v:.15g}' for v in (*a,*b)) for a,b in zip(pts,pts[1:]+pts[:1]))+'\n\n'
    doc+='IBCS_Resistances:\n\nDielectrics:\n'
    for i,medium in enumerate(MEDIA,1):
        doc+=' '.join(map(str,[i,*medium]))+'\n'
    return doc

def angles(n,m):
    # Multipliers coprime to the two incidence counts and the two receiver counts.
    inc=[(29*i%n)* (360//n)-180 + .125 for i in range(n)]
    obs=[(107*j%m)*(180/(m//2)) - 180 + .0625 for j in range(m)]
    assert len(set(inc))==n and len(set(obs))==m
    return inc,obs

def child(a):
    import numpy as np
    sys.path.insert(0,str(a.root.resolve()/'tools/GHOST'))
    from ghost_backend.execution.options import automatic_run, execution_scope, cpu_allocation_scope
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.selection import select_bistatic_backend
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey
    from ghost_backend.twod import fields
    if a.rings:
        infile=a.out/f'six_rings_{a.rings}.geo'
        text=radial_fixture(a.rings)
    else:
        infile=a.out/('bonded_cells.geo' if a.junction else 'seven_ellipses.geo')
        text=junction_fixture() if a.junction else fixture()
    with tempfile.NamedTemporaryFile(dir=a.out,mode='w',encoding='utf-8',delete=False) as tmp:
        tmp.write(text)
    os.replace(tmp.name,infile)
    geom,base = load_geometry_snapshot(str(infile),{})
    n,m=(90,721) if a.wide else (30,361)
    inc,obs=angles(n,m)
    cfg=dict(automatic_run('bistatic')['execution_options'],basis_order=2,factorization=a.mode,
             assembly_threads=1,blas_threads=1,ram_budget_gib=a.budget,mesh_grading=False)
    kw=dict(geometry_snapshot=geom, geometry_units='meters', material_base_dir=base,
            frequencies_ghz=FREQS, incidence_angles_deg=inc, observation_angles_deg=obs)
    rec=dict(mode=a.mode, frequencies=FREQS, grid=[n,m], budget_gib=a.budget,
             regions=7 if (a.junction or a.rings) else 8, material_wavenumbers=7 if (a.junction or a.rings) else 8, operators=[], candidates={})
    write=lambda:(a.out/f'{a.label}.json').write_text(json.dumps(rec,indent=2)+'\n')
    rawfun=fields._solve_fields
    def inspect(mesh,mat,*args,**kwargs):
        ev=getattr(mat,'evidence',{})
        rec['operators'].append(dict(unknowns=mat.shape[0],panels=len(mesh.elements),
            kind=type(mat).__name__,far_lists=ev.get('interaction_lists'),far_bytes=ev.get('far_bytes')))
        return rawfun(mesh,mat,*args,**kwargs)
    with ExitStack() as scope:
        scope.enter_context(cpu_allocation_scope(1))
        scope.enter_context(execution_scope(cfg,memory_budget_gib=a.budget,limit_blas=True))
        scope.enter_context(compact_samples())
        for f in FREQS:
            try:
                plan=select_bistatic_backend(dict(kw,frequencies_ghz=[f]),cfg)
            except MemoryError as e:
                rec['candidates'][f]=str(e)
            else:
                rec['candidates'][f]={'peak_gib':plan['candidates'][a.mode]['peak_gb'],'unknowns':max(v['unknowns'] for v in plan['meshes'])}
        write()
        if a.plan: return
        scope.enter_context(patch.object(fields,'_solve_fields',inspect))
        try:
            result=run_fresh(solve_bistatic_rcs_2d_survey,kw,cfg,'double',False,frequency_workers=1)
        except (ValueError,RuntimeError,MemoryError) as e:
            rec['status']='refused'; rec['reason']=type(e).__name__+': '+str(e);write();return
        md=result['metadata']
        rec['metadata']=[]
        for row in md.get('frequency_metadata') or [md]:
            meta=row.get('metadata',row); rec['metadata'].append({p:{'backend':meta['channel_metadata'][p]['linear_backend'],
                'condition':meta['channel_metadata'][p]['condition_est_max'],'residual':meta['channel_metadata'][p]['residual_norm_max'],
                'degree': meta['channel_metadata'][p]['polynomial_degree'],'passed':bool(meta['channel_metadata'][p]['quality_gate']['passed'])} for p in ('VV','HH')})
        assert md['quality_gate']['passed']
        rows_count=len(FREQS)*n*m
        arrays={}
        for p in ('VV','HH'):
            rows=result['co_solved_samples'][p]
            assert len(rows)==rows_count
            out=np.empty(rows_count,dtype=complex)
            for j,(r,axes) in enumerate(zip(rows,product(FREQS,inc,obs))):
                assert (r['frequency_ghz'],r['theta_inc_deg'],r['theta_scat_deg'])==axes
                out[j]=complex(r['rcs_amp_real'],r['rcs_amp_imag'])
            assert np.isfinite(out).all()
            arrays[p]=out.reshape(len(FREQS),n,m)
        rec['status']='published'
        np.savez(a.out/f'{a.label}.npz',frequencies=FREQS,incidence=inc,observation=obs,**arrays)
        write()
def supervise(a):
    import psutil
    args=[sys.executable,str(Path(__file__).resolve()),str(a.root.resolve()),str(a.out.resolve()),a.mode,str(a.budget),a.label,'--child']
    if a.rings:args.extend(['--rings',str(a.rings)])
    if a.junction:args.append('--junction')
    if a.plan:args.append('--plan')
    if a.wide:args.append('--wide')
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    start=time.monotonic()
    with (a.out/(a.label+'.log')).open('w') as log:
        proc=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,env=env)
        p=psutil.Process(proc.pid);peak=0
        while proc.poll() is None:
            try:
                mem=0
                for process in [p]+p.children(recursive=True):
                    try: mem+=process.memory_info().rss
                    except psutil.NoSuchProcess:pass
                peak=max(peak,mem)
                if mem>2.5*2**30:proc.kill();raise MemoryError('exceeded test host allowance')
            except psutil.NoSuchProcess:break
            time.sleep(.025)
        proc.wait()
    perf=dict(exit_code=proc.returncode,peak_mib=peak/2**20,wall_s=time.monotonic()-start)
    (a.out/(a.label+'.timing.json')).write_text(json.dumps(perf,indent=2)+'\n')
    if proc.returncode:
        print((a.out/(a.label+'.log')).read_text());sys.exit(proc.returncode)
    print(json.loads((a.out/(a.label+'.json')).read_text()),perf,flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root',type=Path);ap.add_argument('out',type=Path);ap.add_argument('mode',choices=('dense','compressed'))
    ap.add_argument('budget',type=float);ap.add_argument('label');ap.add_argument('--plan',action='store_true')
    ap.add_argument('--rings',type=int);ap.add_argument('--junction',action='store_true');ap.add_argument('--wide',action='store_true');ap.add_argument('--child',action='store_true')
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    (child if a.child else supervise)(a)
