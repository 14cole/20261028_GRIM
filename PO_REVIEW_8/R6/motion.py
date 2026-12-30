"""Recheck known rigid motions plus new fixtures. Also measure per-term changes."""
from evidence8 import *
import json

held=[1201,1219,1232,1253,1266]
dev=[39,1089,1167]
F=np.array([2.,5.,10.])
U=np.unique(np.r_[np.arange(0.,360.,30.),AZ])
D=np.unique(np.r_[np.arange(0.,360.,30.),A2])
DIAG=[-1,1200,1216,1232]
def field(t,az,el,f,method,detail):
    d,basis=reg.radar_frame_basis(az,[el],90.)
    tri=m.to_axis_frame(t)
    if method=='pose':
        from fixes import align
        tri,d,basis=align(tri,d,basis)
    if method=='planar':
        from fixes import planar
        tri=planar(tri)
    shape=m.MeshShape(tri)
    assert shape.open_part_count==0
    b=m.MeshBody(shape)
    def solve():
        y=b.fields(d,f,workers=1)
        H=y[:,:,[0,2,2,1]].reshape(len(az),len(f),2,2)
        return np.einsum('nai,nfab,nbi->nfi',basis,H,basis)
    full=solve()
    if detail:
        with patch.object(b,'_bounces',None):
            first=solve()
            e=b.edges_at(f)
            with patch.object(b,'edges_at',return_value=e._replace(share=np.zeros_like(e.share))):
                plate=solve()
        data=np.stack([full,plate,first-plate,full-first])
    else:data=full[None]
    return data,[len(b._corners),len(b._traced),len(b._bounces.corners),shape.extent]
def run(mode):
    raw={}
    summary=[]
    def pair(i,t,tag,az,el,f,rot=0.,flips=0,detail=False):
        cpu,wall=time.process_time(),time.perf_counter()
        a,info=field(t,az,el,f,mode,detail)
        key=f'{i}_{tag}'
        raw[key]=a
        summary.append([i,tag,len(t),el,rot,flips,*info,time.process_time()-cpu,time.perf_counter()-wall,
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
        base=raw[f'{i}_base'][0]
        delta=abs(db(a[0])-db(base))
        print(mode,i,tag,round(delta.max(),4),int((delta>3).sum()),round(summary[-1][-3],2),flush=True)
    if mode in ('stock','pose'):
        for i in dev+held:
            t=reg.fixture(i)[0]
            for tag,xyz,az,r in [('base',t,U,0.),('turn',t@Rotation.from_euler('z',33,degrees=True).as_matrix().T,U+33.,33.),
                        ('mirror',t*[-1,1,1],(180.-U)%360,0.),('cycle',np.roll(t,1,axis=1),U,0.)]:
                pair(i,xyz,tag,az,13.,F,r,detail=(i in dev))
    if mode in ('stock','planar'):
        for i in DIAG:
            name='d'+str(i)
            t=rocket() if i==-1 else reg.fixture(i)[0]
            alt,n=reg.flip_diagonals(t)
            if i==-1:assert n==1082
            pair(name,t,'base',D,60.,[10.],detail=True)
            pair(name,alt,'flip',D,60.,[10.],flips=n,detail=True)
    np.savez_compressed(HERE/f'{mode}_motion.npz',**raw)
    with (HERE/f'{mode}_cost.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('case action triangles el_deg turn_deg flips pieces traced tubes extent_m cpu_s wall_s peak_MiB'.split())
        w.writerows(summary)
if __name__=='__main__':run(sys.argv[1])
