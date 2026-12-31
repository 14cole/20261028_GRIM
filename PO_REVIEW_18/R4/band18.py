"""Reuse the R17 band generator on the new C fin drawing."""
import sys,time,resource
from geometry18 import *
sys.path.insert(0,str(R17/'R6'))
import band
from band import ds,run,FREQ

def setup(case):
    assert case in ('A','C')
    if case=='C':
        ds.geo.CASES['full']=(4,[(12+90*i,20,6,30,-1) for i in range(4)])
        ds.geo.TIP_MM=4.5/ds.long.factor
    band.setup()

def build(work,tag,mesh_only=False):
    setup('C')
    def band_only(n,f,M,**kw):
        start,cpu=time.perf_counter(),time.process_time()
        band.disk('build',work)
        t,ed,_,N=ds.s.band('full',n,1,False,False)
        U=ds.s.transformation(t,ed,N)
        root,xyz=ds.geo.junction(t,ed)
        drawing_check(dict(sides=ds.split.sides,root_xyz=xyz,ratio=ds.split.ratio,
             points=ds.split.points,N=N,ed=ed,mask=ds.split.mask,root=root),'C')
        with np.load(R16/'R2/mesh.npz') as a:
            np.testing.assert_array_equal(t[:4176],a['t'][:4176])
            for name,q in [('far',ds.far17),('near',ds.fw.quad(6)),('hi',ds.fw.quad(16))]:
                np.testing.assert_array_equal(a[name],q)
        if mesh_only:
            print('C drawing and rules verified',t.shape,len(root))
            raise SystemExit
        k,perm=ds.fundamental(t,ed,N,FREQ[tag],U,ds.geo.AZ[:18],ds.geo.EL,True)
        cost=[time.process_time()-cpu,time.perf_counter()-start,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
        np.savez_compressed(work/'raw_info.npz',t=t,k=k,ed=ed,perm=perm,cost=cost)
        print('full band ready',cost,flush=True)
        raise SystemExit
    run.solve.fixed.compress.run=band_only
    run.solve.run(6,16,'cross')

if __name__=='__main__':build(Path(sys.argv[1]),sys.argv[2],len(sys.argv)>3)
