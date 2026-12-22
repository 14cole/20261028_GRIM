import sys,os,json,time,run,numpy as np
from ghost_backend.compressed import hmatrix as H
if os.path.basename(os.environ['GHOST_ROOT'])=='tight':
    _f=H.fit_tolerance;H.fit_tolerance=lambda *a,**k:.1*_f(*a,**k)
if os.path.basename(os.environ['GHOST_ROOT'])=='third':
    _g=H.fit_tolerance;H.fit_tolerance=lambda *a,**k:.3*_g(*a,**k)
if os.path.basename(os.environ['GHOST_ROOT'])=='cut':
    _r=H.recompress;H.recompress=lambda u,v,t:_r(u,v,.1*t)
name,s,fs=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
F,m,w=run.call(name,s,sys.argv[4],int(sys.argv[5]),fs);n=getattr(H,'LAST',None)
print(json.dumps(dict(arm=os.path.basename(os.environ['GHOST_ROOT']),case=name,mode=sys.argv[4],basis=os.environ.get('BASIS','1'),N=m['dense_largest_system'],be=m['linear_backend'],wall=round(w,1),peak=m['runtime_profile']['sampled_peak_process_rss_bytes']>>20,nested=bool(n),asm=round(m['runtime_profile']['stage_seconds'].get('hmatrix_assembly',0),1),cond=m['condition_est_max'],angles=len(F))))
np.save(f"{run.S}/X-{sys.argv[4]}{os.environ.get('BASIS','1')}-{os.path.basename(os.environ['GHOST_ROOT'])}-{name}.npy",F)
