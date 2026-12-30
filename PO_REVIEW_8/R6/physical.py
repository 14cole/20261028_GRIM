"""Retest the two geometry normalizations against held-back external Maxwell fields."""
from fixes import *
sys.path.insert(0,str(REPO/'PO_REVIEW_6/R5'))
import vehicle as g

def run(method):
    start=time.process_time()
    total=time.perf_counter()
    data={}
    for key in ('quad','offset'):
        t=g.exterior(key,4)
        d,P=reg.radar_frame_basis(g.AZ,g.EL,90.)
        tri=m.to_axis_frame(t)
        st=time.process_time()
        clock=time.perf_counter()
        if method=='pose':tri,d,P=align(tri,d,P)
        if method=='planar':tri=planar(tri)
        b=m.MeshBody(m.MeshShape(tri))
        assert not b.shape.open_part_count
        y=b.fields(d,[3.,5.],workers=1)
        H=y[:,:,[0,2,2,1]].reshape(len(d),2,2,2)
        data[key]=np.einsum('nai,nfab,nbi->nfi',P,H,P).reshape(len(g.AZ),len(g.EL),2,2)
        data[key+'_cost']=np.array([len(t),time.process_time()-st,time.perf_counter()-clock,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
        print(key,method,data[key+'_cost'],flush=True)
    np.savez_compressed(HERE/f'physical_{method}.npz',**data)
if __name__=='__main__':run(sys.argv[1])
