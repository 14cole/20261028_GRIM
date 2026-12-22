"""Optical theorem for lossless conductors: total scattered power against the forward amplitude, forced compressed.
The amplitude's constant phase and scale come from the analytic series of a circle, not from the tested shape."""
import sys
kind,sys.argv=sys.argv[1:],['phys.py','none','pec-setup',"1"]
src=open('phys.py').read().split("kind=sys.argv[1]")[0]
exec(src)
OBS=np.arange(0,360,.5);INC=[41.]
def amp(g,f):
    r=solve(solver.solve_bistatic_rcs_2d,g,[f],INC,list(OBS));z=r['samples']
    F=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in z]).reshape(-1,2)
    lab=[str(z[i].get('polarization',z[i].get('pol',''))) for i in(0,1)]
    return F,r['metadata']['dense_largest_system'],r['metadata']['linear_backend'],lab
def scaled(F,cal):
    A=F/cal;fw=A[(OBS==(INC[0]+180)%360)][0]
    return [float('%.1e'%((abs(A[:,p])**2).mean()/-fw[p].real-1)) for p in(0,1)]
a=.05;f=3.;k=2*math.pi*f*1e9/299792458.;x=k*a;n=np.arange(-60,61);e=1600
R=a*math.sqrt(2*math.pi/(e*math.sin(2*math.pi/e)));pts=[(R*math.cos(-2*math.pi*i/e),R*math.sin(-2*math.pi*i/e)) for i in range(e)]
F,N,be,lab=amp(snap(2,'0 0 0',pts,2),f)
cE,cH=-jv(n,x)/hankel2(n,x),-jvp(n,x)/h2vp(n,x);best=None
i=int(np.flatnonzero(OBS==(INC[0]+180)%360)[0])
for o in((cE,cH),(cH,cE)):
    A=np.stack([(c*np.exp(1j*n*np.deg2rad(OBS-INC[0]-180)[:,None])).sum(1) for c in o],1);cal=F[i]/A[i];miss=abs(F/cal-A).max(0)/abs(A).max(0)
    if best is None or miss.max()<best[1].max():best=(cal,miss)
cal,miss=best;print(json.dumps(dict(arm=os.path.basename(os.environ['GHOST_ROOT']),circle_N=N,be=be,pattern_miss=[float('%.1e'%v) for v in miss],balance=scaled(F,cal),scale=[str(np.round(c,6)) for c in cal])),flush=True)
for name in kind:
    g=build_geometry_snapshot(*parse_geometry(U.text(name))) if name in U.SHAPES else run.geometry(run.S+'/base',name)[0]
    f2=U.SHAPES[name][0] if name in U.SHAPES else run.FREQ[name]
    F,N,be,_=amp(g,f2);q=2*math.pi*f2*1e9/299792458.
    print(json.dumps(dict(shape=name,N=N,be=be,balance=scaled(F,cal),balance_if_scale_sqrt_k=scaled(F,cal*math.sqrt(k/q)))),flush=True)
