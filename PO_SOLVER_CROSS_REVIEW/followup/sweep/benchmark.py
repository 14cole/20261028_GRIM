from per_frequency import *
import csv,time,resource,sys
from GRIM_Backend.geometry.surface import read_surface_blocks
from GRIM_Backend.po.calculation import coated_skin as cs
from ghost_backend.assembly.fields import radar_frame_basis
EX=Path(m.__file__).parents[1]/'example'
az=[0,45,60,89,144,222,270,310]
el=[0,20]
def prepare(coated,f):
    t,b,n=read_surface_blocks(str(EX/'rocket.exo'))
    t=m.to_axis_frame(t)*m.UNIT_SCALE['inches']
    if coated:
        files,ids=m._block_materials(EX/'rocket.exo',n,{'nose':EX/'magnetic_100mil.csv','body':None,'fins':EX/'dielectric_100mil.csv'})
        s=m.MeshShape(t,skin=np.array(ids)[b],blocks=(b,n))
        z=np.array([cs.bounded(cs.skin_impedance(p,f)) for p in files])
    else:s=m.MeshShape(t);z=None
    return m.MeshBody(s),z
def measure(coated,mode,task):
    if task=='grid':
        f=np.array([1.,3.,4.,5.,6.,7.,8.,9.,10.]);A,E=az,el
    elif task=='band':
        f=np.linspace(1.,10.,16);A,E=[60,222],[0]
    elif task=='try':
        f=np.array([1.,5.,10.]);A,E=[60],[0]
    L,B=radar_frame_basis(A,E,90)
    u,z=prepare(coated,f)
    blocks=[np.arange(len(f))]
    if mode=='single':blocks=[np.array([i]) for i in range(len(f))]
    if mode=='tile':blocks=[np.arange(i,len(f),2) for i in range(2)]
    if mode in ('mask','tile','fused'):install(u)
    if mode=='fused':fuse(u)
    t0=time.process_time();wall=time.perf_counter()
    X=np.empty((len(L),len(f),3),complex)
    b=u._bounces
    count=np.empty((len(L),len(f)),int)
    share=np.empty((len(L),len(f)))
    for q in blocks:
        b.detail=[]
        X[:,q]=u.fields(L,f[q],impedance=None if z is None else z[:,q],workers=1)
        if mode=='single':
            share[:,q]=u.left_over[:,None]
            count[:,q]=u.most_bounces[:,None]
        elif mode=='batch':
            share[:,q]=u.left_over[:,None]
            count[:,q]=u.most_bounces[:,None]
        else:
            for i,(mx,le) in enumerate(b.detail):
                count[i,q]=mx
                share[i,q]=u.left_over[i]*le/le.max() if le.max() else le
            assert len(b.detail)==len(L)
    J=X[:,:,[0,2,2,1]].reshape(len(L),len(f),2,2)
    X=np.einsum('nai,nfab,nbj->nfij',B,J,B).reshape(len(L),len(f),4)[...,[0,3,1]]
    elapsed=time.process_time()-t0,time.perf_counter()-wall,resource.getrusage(0).ru_maxrss/1024
    key=task+('_coat' if coated else '_bare')
    np.savez(key+'_'+mode+'.npz',x=X,f=f,az=A,el=E,count=count,share=share)
    row=[key,mode,len(L),len(f),*elapsed,getattr(b,'forks',-1)]
    print(row,flush=True)
    with open('timing.csv','a') as out:csv.writer(out).writerow(row)
if __name__=='__main__':measure(bool(int(sys.argv[1])),sys.argv[2],sys.argv[3])
