"""Matched block inputs with exactly the same accumulation order required for every channel."""
import numpy as np,sys,hashlib,time,statistics,csv
sys.path.insert(0,'stock')
from scripts.check_twod_far_quadrature import table,op
from ghost_backend.twod.assembly.native import far
from tunedfar import install
orig=far.library_path
def select(a):
    far.library_path=orig
    if a!='shipped':return install(a)
    for f in (far.library,far.flux_library,far.tile_library,far.scatter_library,far._dll):f.cache_clear()
    return far
def digest(a):
    if a is None:return 'none'
    return hashlib.sha256(b''.join(t.tobytes()for t in a if t is not None)).hexdigest()
def inputs(seed,n,q,width,k,mode,align=False,light=False):
    rng=np.random.default_rng(seed)
    t,w=op._get_quadrature(q)
    start=rng.uniform(0,2,(2,n,2))
    segment=rng.uniform(-.019,.019,(2,n,2))
    if align:
        start[0,:,0]=np.linspace(0,1,n)
        start[1]=start[0]
        segment[:]=[.012,-.01]
    start[1,:,1]+=2.5
    obs,src=start[:,:,None,:]+segment[:,:,None,:]*t[None,None,:,None]
    normal=segment[:,:,::-1]*[-1.,1.]/np.linalg.norm(segment,axis=-1)[:,:,None]
    mask=rng.random((n,n))>(.73 if light else .05)
    p=op._polynomial_values(t,width-1)
    args=(table(k),k,obs,src,w,p,*normal,mask,bool(seed%2),'s'in mode,'k'in mode,'t'in mode)
    return args,dict(direct_flux='f'in mode)
def trial(arms,rounds,tag):
    records=[]
    for i,(q,mode)in enumerate([(5,'s'),(7,'s'),(5,'sk'),(7,'sk'),(5,'skt'),(7,'skt')]):
        for j,k in enumerate([6.,12.-.35j]):
            args,kw=inputs(312+i,144,q,2,k,mode,j==0)
            ref=digest(select('shipped').far_block(*args,**kw))
            assert ref!='none'
            vals={a:[]for a in arms}
            for r in range(rounds):
                for a in arms[r%len(arms):]+arms[:r%len(arms)]:
                    f=select(a)
                    t=time.perf_counter()
                    y=f.far_block(*args,**kw)
                    vals[a].append(time.perf_counter()-t)
                    assert digest(y)==ref,(q,k,a)
            for a,v in vals.items():
                records.append(dict(order=q,ops=mode,geometry=['regular','random lossy'][j],arm=a,median=statistics.median(v),
                    trials=' '.join('%.8f'%t for t in v),digest=ref))
            print(q,mode,j,[round(statistics.median(v)*1000,2)for v in vals.values()],flush=True)
    with open('q/results/'+tag+'.csv','w')as f:
        w=csv.DictWriter(f,list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
if __name__=='__main__':trial(['shipped','rebuilt','single','inline'],5,'farbench')
