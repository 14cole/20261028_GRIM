"""Oblique transmission seam and two controls for a future independent multi-trace solver."""
from pathlib import Path
import json, os, resource, sys, time
import numpy as np

OUT=Path(__file__).resolve().parent/'results'
OUT.mkdir(exist_ok=True)
GHZ=5.0
ANGLES=np.arange(0.,360.,2.)
NW=np.array([-.034,.021]); NE=np.array([.035,.019])
SW=np.array([-.027,-.022]); SE=np.array([.039,-.019])
top=np.array([-.004,.018]); bottom=np.array([.006,-.025])
left=[bottom,SW,NW,top]
right=[top,NE,SE,bottom]
medium1=(2.7,-.11,1.1,-.025)
medium2=(5.4,-.34,1.45,-.12)
def geometry(kind,scale,depth):
    chains=[('left',3,1,0,left),('right',3,1 if kind=='plain' else 2,0,right)]
    if kind!='plain':
        chains.append(('seam',5,2,1,[top,bottom]) if kind=='reverse' else ('seam',5,1,2,[bottom,top]))
    lines=['Title: Oblique dielectric junction']
    for name,code,pos,neg,points in chains:
        lines.extend([f'Segment: {name} {code}',f'properties: {code} 1 0 {pos} {neg}'])
        for a,b in zip(points[:-1],points[1:]):
            count=int(np.ceil(np.linalg.norm(b-a)/scale))
            fractions=list(np.linspace(0,1,count+1))
            for i in range(1,depth+1):
                h=0.5**i/count
                fractions.extend([h,1.-h])
            nodes=[a+(b-a)*u for u in sorted(fractions)]
            for u,v in zip(nodes[:-1],nodes[1:]):
                lines.append(' '.join(f'{x:.16g}' for x in [*u,*v]))
    lines+=['IBCS_Resistances:','','Dielectrics:','1 '+' '.join(map(str,medium1))]
    if kind!='plain':
        lines+=['2 '+' '.join(map(str,medium1 if kind=='equal' else medium2))]
    return '\n'.join(lines)+'\n'

def run(root,kind,p,scale,depth):
    sys.path.insert(0,str(root.resolve()/'tools/GHOST'))
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    begin=time.perf_counter()
    key=f'{kind}-p{p}-um{round(scale*1e6)}-d{depth}'
    lit=geometry(kind,scale,depth)
    (OUT/(key+'.geo')).write_text(lit)
    snap=build_geometry_snapshot(*parse_geometry(lit))
    try:
     with cpu_allocation_scope(1):
        r=solve_monostatic_rcs_2d(snap,[GHZ],ANGLES.tolist(),geometry_units='meters',
            strict_quality_gate=True,compute_condition_number=True,
            execution_options=dict(mesh_strategy='global',basis_order=p,factorization='dense',
                mesh_grading=False,assembly_threads=1,blas_threads=1,rhs_compression='off',angle_batch_size=256))
    except ValueError as ex:
        if 'Quality gate' not in str(ex): raise
        (OUT/(key+'.json')).write_text(json.dumps(dict(returned=False,reason=str(ex),wall_s=time.perf_counter()-begin,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),indent=2)+'\n')
        return
    fields={'angles':ANGLES}
    for pol,label in [('TE','VV'),('TM','HH')]:
        fields[pol]=np.array([complex(a['rcs_amp_real'],a['rcs_amp_imag']) for a in r['co_solved_samples'][label]])
    np.savez_compressed(OUT/(key+'.npz'),**fields)
    rec={'fixture':kind,'GHz':GHZ,'degree':p,'max_side_m':scale,'dyadic_depth':depth,
         'wall_s':time.perf_counter()-begin,'peak_MiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    rec.update({k:r['metadata'].get(k) for k in ('panel_count','dense_largest_system','condition_est_max','residual_norm_max','quality_gate')})
    (OUT/(key+'.json')).write_text(json.dumps(rec,indent=2,default=str)+'\n')

def score():
    def diff(x,y):
        with np.load(OUT/(x+'.npz')) as a, np.load(OUT/(y+'.npz')) as b:
            return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in ['TE','TM']}
    pairs=[
        ('equal-p3-um1800-d6','plain-p3-um1800-d6'),
        ('equal-p3-um1100-d6','plain-p3-um1100-d6'),
        ('contrast-p3-um1800-d6','contrast-p3-um1100-d6'),
        ('contrast-p2-um1100-d6','contrast-p3-um1100-d6'),
        ('reverse-p3-um1800-d6','contrast-p3-um1800-d6'),
        ('contrast-p3-um1100-d6','plain-p3-um1100-d6')]
    val={f'{x} / {y}':diff(x,y) for x,y in pairs}
    (OUT/'comparisons.json').write_text(json.dumps(val,indent=2)+'\n')
    print(val)
if __name__=='__main__':
    if sys.argv[1]=='score':score()
    else:run(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]))
