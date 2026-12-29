from generate import *
for span in [.25,.5,1.,1.5]:
    for name in ['0','AB']:
        for level in ([1.45,1.85,2.05] if span==.25 else [1.45,1.85]):
            dest=Path(f'cache/cut{span}_{name}_{level}.npz')
            if dest.exists():continue
            t=time.time()
            F,e,(N,M)=solve_body(shape(level,cases[name],cut=span*299792458/2e9/.0254),
                                 2.,az,0.,12 if level==1.45 else 16,7 if level==1.45 else 10)
            np.savez(dest,F=F,rms=e,N=N,M=M,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,seconds=time.time()-t)
            print(span,name,level,e,N,M,time.time()-t,flush=True)
