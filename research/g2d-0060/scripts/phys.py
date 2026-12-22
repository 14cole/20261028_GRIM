"""Analytic circles, bistatic reciprocity and lossless power balance for one arm (small systems, forced compressed)."""
import sys,os,json,math
import run,numpy as np
import unseen as U
from scipy.special import jv,hankel2,jvp,h2vp
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import execution_scope
def snap(tag,mat,points,n):
    L=['Title: c',f'Segment: a {tag}',f'properties: {tag} {n} {mat}']
    for p,q in zip(points,points[1:]+points[:1]):L.append(' '.join('%.15g'%c for c in (*p,*q)))
    return build_geometry_snapshot(*parse_geometry('\n'.join(L+['','IBCS_Resistances:','','Dielectrics:','1 3.4 0 1 0',''])))
OPT=dict(basis_order=1,mesh_strategy='global',assembly_threads=1,blas_threads=1,factorization='compressed',angle_batch_size=256)
def solve(fn,*a,**k):
    with execution_scope(OPT,limit_blas=True,memory_budget_gib=8.),compact_samples():
        return fn(*a,geometry_units='meters',material_base_dir=run.S+'/base',strict_quality_gate=True,compute_condition_number=True,**k)
kind=sys.argv[1];out=dict(kind=kind,arm=os.path.basename(os.environ['GHOST_ROOT']))
if kind in('pec','diel'):
    a=.05;c0=299792458.;res=[]
    for edges in (int(x) for x in sys.argv[2].split(',')):
        # equal-area polygon
        R=a*math.sqrt(2*math.pi/(edges*math.sin(2*math.pi/edges)));pts=[(R*math.cos(-2*math.pi*i/edges),R*math.sin(-2*math.pi*i/edges)) for i in range(edges)]
        f=3.;k=2*math.pi*f*1e9/c0;r=solve(solver.solve_monostatic_rcs_2d,snap(2 if kind=='pec' else 3,'0 0 0' if kind=='pec' else '0 1 0',pts,2),[f],[0.,37.,90.,180.])
        z=r['samples'];S=np.array([x['rcs_db'] for x in z]).reshape(4,2)
        n=np.arange(-60,61);x=k*a;m=math.sqrt(3.4);W=[]
        J,dJ,Hh,dH=jv(n,x),jvp(n,x),hankel2(n,x),h2vp(n,x)
        Ji,dJi=jv(n,m*x),jvp(n,m*x)
        for pol in('E','H'):
            if kind=='pec':c=-(J/Hh if pol=='E' else dJ/dH)
            else:
                g=m if pol=='E' else 1/m
                c=-(J*g*dJi-dJ*Ji)/(Hh*g*dJi-dH*Ji)
            W.append(10*math.log10(4/k*abs(np.sum(c*(-1.)**n))**2))
        pair=sorted(W);got=sorted(S[0])
        res.append(dict(N=r['metadata']['dense_largest_system'],be=r['metadata']['linear_backend'],db_error=[float('%.2e'%(g-w)) for g,w in zip(got,pair)],angle_spread=float('%.1e'%np.ptp(S,axis=0).max())))
    out['res']=res
else:
    name,s=sys.argv[2],float(sys.argv[3])
    g=build_geometry_snapshot(*parse_geometry(U.text(name))) if name in U.SHAPES else run.geometry(run.S+'/base',name)[0]
    for seg in g['segments']:
        kk=int(seg['properties'][1]);seg['properties'][1]=str(max(8,round(kk*s)))
    f=U.SHAPES[name][0] if name in U.SHAPES else run.FREQ[name]
    ang=[3.,41.,77.,160.,213.,298.];back=[(x+0.)%360 for x in ang]
    r=solve(solver.solve_bistatic_rcs_2d,g,[f],ang,ang)
    z=r['samples'];out['keys']=list(z[0])[:20]
    F=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in z]).reshape(len(ang),len(ang),2)
    out['recip']=[float('%.1e'%(abs(F[...,p]-F[...,p].T).max()/abs(F[...,p]).max())) for p in(0,1)];out['N']=r['metadata']['dense_largest_system']
print(json.dumps(out))
