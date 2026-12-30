"""New slotted cases with unrelated widths, materials and pairs spanning octave thresholds."""
import warnings
from repeat import *
from unittest.mock import patch
from GRIM_Backend.po.calculation.small_roundings import LowSteps

# Fixed 1 Hz offset on either side of the wavenumber threshold.
T=np.array([32.,64.,128.])*m.C0/(2*np.pi*1.e9)
F=np.sort(np.r_[T-1.e-9,T+1.e-9,[3.4,5.,9.6]])
def unrounded(heights):
    h,j=np.unique(heights,return_inverse=True)
    share=(np.arange(len(h))[:,None]==j).astype(float)
    return LowSteps(h[h>0.],share[h>0.])

def held():
    yield 'G',pod(n=18,r=38,w=138,span=21,h=6.1,half=1.05),9.5,None
    yield 'H',pod(n=30,r=57,w=116,span=26,h=6.7,half=1.1,flip=True),8.5,1
    yield 'I',slot(center=18,width=153,half=.94,flip=True,lower_step=2.84000035,upper_step=5.2800004),10.5,1

def trial(method):
    out=dict(frequency=F)
    with (OUT/f'{method}_challenge.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('case triangles el_deg bounces call list_GHz steps_mm cpu_s wall_s peak_MiB'.split())
        for name,t,el,bounce in held():
            def one(fs,call):
                start=clock()
                b=prepare(t,bounce)
                e=b.edges_at(fs)
                a=field(b,el,fs,e)
                w.writerow([name,len(t),el,bounce or 'auto',call,'/'.join(map(str,fs)),
                            '/'.join(map(str,e.low.height*1e3)),*elapsed(start)])
                fp.flush()
                return a
            multi=one(F,'ascending')
            out[name+'_group']=multi
            if method=='new':
                alone=np.concatenate([one([f],'alone') for f in F],axis=1)
                rev=one(F[::-1],'descending')[:,::-1]
                seq=np.array([5,7,0,5,1,6,8,4,3,2,8,4])
                scramble=one(F[seq],'shuffled')
                out[name+'_alone']=alone
                out[name+'_rev']=rev
                out[name+'_seq']=seq
                out[name+'_scramble']=scramble
                print(name,'GHz list shifts',max(abs(db(multi)-db(alone)).ravel()),
                      abs(db(rev)-db(alone)).max(),abs(db(scramble)-db(alone[:,seq])).max(),flush=True)
                b=prepare(t,bounce)
                e=b.edges_at(F)
                # Zero lift for any rungs where the hidden contribution vanishes.
                weights=e.low.share@e.rungs
                weights=np.vstack([1.-weights.sum(axis=0),weights])
                assert min(weights.ravel())>-1e-12
                pieces=[]
                for h in np.r_[0.,e.low.height]:
                    low=LowSteps.of(np.full(len(e.rungs),h))
                    pieces.append(field(b,el,F,e._replace(low=low)))
                out[name+'_pieces']=np.stack(pieces)
                out[name+'_weights']=weights
                out[name+'_height']=np.r_[0.,e.low.height]
                out[name+'_reference']=np.einsum('ij,iajp->ajp',weights,np.stack(pieces))
                print(name,'isolated',abs(db(out[name+'_reference'])-db(multi)).max(),flush=True)
                with patch.object(LowSteps,'of',staticmethod(unrounded)):
                    z=b.edges_at(F)
                    out[name+'_exact']=field(b,el,F,z)
                    out[name+'_raw']=z.low.height
            print(method,name,'done',flush=True)
    np.savez_compressed(OUT/f'{method}_challenge.npz',**out)
    origin()
if __name__=='__main__':trial(sys.argv[1])
