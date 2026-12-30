"""Recompute the cutoff with the squared metric used on the other side of the comparison."""
from probe import mesh,run,m,HERE,g,po,patch,np,sys
import inspect,textwrap
from GRIM_Backend.geometry.surface import TriangleSurface

def squared():
    fn=m._Bounces._at_joint
    code=textwrap.dedent(inspect.getsource(fn))
    old='radius = np.linalg.norm(corners - middle[:, None], axis=2).max(axis=1)'
    calc='offset = corners - middle[:, None]\n    r2 = np.einsum("ijk,ijk->ij", offset, offset).max(axis=1)\n    radius = np.sqrt(r2)'
    assert code.count(old)==1 and code.count('radius[piece] ** 2')==1
    ns=dict(vars(m))
    exec(code.replace(old,calc).replace('radius[piece] ** 2','r2[piece]'),ns)
    return ns[fn.__name__]

def test(name):
    tri,p,n=mesh()
    if name in ('A','C'):
        angle,h,a,b,s,t={'A':(12.,18.,4.,22.,0.,5.),'C':(7.25,16.,18.,46.,-1.75,6.)}[name]
        g.CASES['full']=(4,[(angle+90*i,h,a,b,s) for i in range(4)])
        g.TIP_MM=t/po.long.factor
        tri=g.exterior('full',3)
    freq=[3.,5.] if name=='C' else [3.,5.,10.]
    method=squared()
    base=m._Bounces._at_joint
    def audit(self,corners,normals,cancel):
        shape=self.shape
        # All wall and fin triangles on these drawings fit the initial limit.
        rest=np.flatnonzero(~shape.free & (shape.area>0))
        np.testing.assert_array_equal(corners,shape.triangles[rest])
        old=base(self,corners,normals,cancel)
        new=method(self,corners,normals,cancel)
        trace=dict(face=rest,old=old,new=new,n=len(tri),triangles=shape.triangles,normals=shape.normals)
        rows=[]
        if name=='B':
            np.testing.assert_array_equal(shape.triangles,m.to_axis_frame(tri))
            for face in [308,3818,7328,10838]:
                z=shape.triangles[face];center=z.mean(0)
                diff=z-center
                rr=np.einsum('ij,ij->i',diff,diff).max()
                r=np.linalg.norm(diff,axis=1).max()
                cand=shape.triangles-center
                rise=(cand@shape.normals[face]).max(1)
                idx=np.flatnonzero(rise>.25*r)
                d,w=TriangleSurface._closest_on_triangles(np.broadcast_to(center,(len(idx),3)),shape.triangles[idx])
                win=d.argmin()
                assert np.array_equal(w[win],z[np.argmax(np.linalg.norm(diff,axis=1))])
                assert d[win]==rr
                k=np.searchsorted(rest,face)
                assert old[k]==(d[win]<=r**2) and new[k]
                rows.append([face,idx[win],r,r*r,rr,d[win],rise[idx[win]],old[k],new[k]])
        trace['rows']=np.array(rows)
        print('joint decisions',name,old.sum(),new.sum(),rest[old!=new][:24],flush=True)
        np.savez_compressed(HERE/(name+'_audit.npz'),**trace)
        return new
    with patch.object(m._Bounces,'_at_joint',audit):
        run(name+'_trial',tri,freq=freq)

if __name__=='__main__':
    for name in sys.argv[1:]:test(name)
