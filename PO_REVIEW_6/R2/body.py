"""Separate copy of the submitted PO, independent triangle builders and geometry checks."""
from pathlib import Path
import os,sys,time,resource
import numpy as np
from first import trial
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
APP=Path(os.environ['GRIM_ROOT']).resolve()
assert APP!=REPO
sys.path.insert(0,str(REPO/'PO_REVIEW_5/R3'))
from contact import inputs,checks,m,radar_frame_basis,origin
origin()
from targets import AZ,CASES

def geometry(name,union=False,flip=False):
    a,b,w,h,lip,d,f,el,taper,split=CASES[name]
    if not union:
        left=checks.box([-a,0,h-lip],[0,w,h],bool(split)!=flip)
        right=checks.box([0,0,0],[b,w,h+d],flip)
        t=np.concatenate([left,right])
    else:
        # Extrude the outer polygon. Vertices 4 and 7 split the left edge
        # of the right prism without leaving any internal or hanging edges.
        poly=np.array([[0,0],[b,0],[b,h+d],[0,h+d],[0,h],[-a,h],
                       [-a,h-lip],[0,h-lip]])
        v=np.zeros((16,3))
        v[:,[0,2]]=np.vstack([poly,poly])
        v[8:,1]=w
        # Two alternate cap triangulations with the same perimeter.
        cap=np.array([[0,1,7],[7,1,4],[4,1,2],[4,2,3],[7,4,5],[5,6,7]] if not flip else
                     [[0,1,7],[7,1,2],[7,2,4],[4,2,3],[6,7,4],[6,4,5]])
        side=np.array([[i,8+i,8+(i+1)%8,(i+1)%8] for i in range(8)])
        if flip:side=np.roll(side,1,axis=1)
        t=v[np.vstack([cap,8+cap[:,::-1],side[:,[0,1,2]],side[:,[0,2,3]]])]
    t[...,0]*=1.+taper*t[...,1]/w
    t*=.001
    volume=(a*lip+b*(h+d))*w*(1+.5*taper)*1e-9
    np.testing.assert_allclose(np.linalg.det(t).sum()/6,volume,rtol=1.e-12)
    return t

def run(name,mode,bounce):
    union=mode.startswith('union')
    t=geometry(name,union,mode=='union_flip')
    f,el=CASES[name][6:8]
    mixed=[f,1.,10.]
    t0,c0=time.perf_counter(),time.process_time()
    shape=m.MeshShape(m.to_axis_frame(t))
    assert shape.open_part_count==0 and shape.part_count==(1 if union else 2)
    b=m.MeshBody(shape,bounces=bounce)
    directions,basis=radar_frame_basis(AZ,[el],90.)
    def solve(fs):
        e=b.edges_at(fs)
        a=b.fields(directions,fs,workers=1,edges=e)[:,0,[0,2,2,1]].reshape(len(AZ),2,2)
        amp=np.einsum('nai,nab,nbi->ni',basis,a,basis)
        z,x,_=e.middle.T
        rim=(abs(x)<1e-10)&(abs(z-t[...,2].max())<1e-10)&(abs(e.along[:,2])>.9999)
        length=e.length[rim]@e.share[rim]@e.rungs[:,0]
        return amp,1000*length
    a,rim=solve([f])
    c1,t1=time.process_time(),time.perf_counter()
    other,rim2=solve(mixed)
    return dict(amp=a,batch=other,triangles=len(t),GHz=f,el=el,rim_mm=rim,
                grouped_rim_mm=rim2,cpu_s=c1-c0,wall_s=t1-t0,extra_cpu_s=time.process_time()-c1,
                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)

if __name__=='__main__':
    mode=sys.argv[1]
    data={}
    with trial(mode if mode in ('ray','ribbon') else 'base'):
        for name in CASES:
            for tag,bounce in [('one',1),('auto',None)]:
                z=run(name,mode,bounce)
                data.update({name+'_'+tag+'_'+k:v for k,v in z.items()})
                print(mode,name,tag,z['rim_mm'],z['grouped_rim_mm'],z['cpu_s'],flush=True)
    np.savez_compressed(HERE/f'{mode}.npz',**data)
