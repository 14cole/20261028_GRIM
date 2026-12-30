"""Isolate the coated-edge table's separate dependence on the zero-impedance mask."""
from challenge import *
from contextlib import nullcontext
ce=m.coated_skin.CoatedEdges
original=ce.__init__

def by_metal(self,angles,impedance,cancel_check=None):
    z=np.asarray(impedance,complex)
    patterns,which=np.unique(z==0.,axis=1,return_inverse=True)
    if patterns.shape[1]==1:
        original(self,angles,z,cancel_check)
        return
    self.impedance=z
    self.metal=(z==0.).all(axis=0)
    for i in range(patterns.shape[1]):
        col=which.ravel()==i
        other=object.__new__(ce)
        original(other,angles,z[:,col],cancel_check)
        if i==0:
            self.step=other.step
            self.angles=other.angles
            self.table=np.empty(other.table.shape[:2]+(z.shape[1],2),complex)
        self.table[:,:,col]=other.table

def cases():
    yield 'strict',checks.box([0.,0.,0.],[.19,.14,.06]).astype('f4').astype(float),0.,np.array([1.,1.018,10.])
    yield 'slot',slot(center=19,width=158,half=.92,flip=True),0.,np.array([1.15,3.4,5.,7.])
    yield 'tilt',slot(center=28,width=125,half=1.2),9.,np.array([1.8,4.,6.,9.])
def gather(tag):
    out={}
    with (OUT/f'{tag}_metal.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('case triangles el_deg call cpu_s wall_s peak_MiB'.split())
        with (patch.object(ce,'__init__',by_metal) if tag=='partition' else nullcontext()):
            for case,t,el,fs in cases():
                out[case+'_f']=fs
                z=np.full(len(fs),(100.+80j)/m.coated_skin.ETA0)
                d,p=radar_frame_basis(AZ,[el],90.)
                for call in ['uniform','mixed']:
                    if call=='mixed':z[0]=0.
                    start=clock()
                    b=prepare(t,1)
                    a=b.fields(d,fs,impedance=z,workers=1)
                    cost=elapsed(start)
                    H=a[:,:,[0,2,2,1]].reshape(len(AZ),len(fs),2,2)
                    out[case+'_'+call]=np.einsum('nai,nfab,nbi->nfi',p,H,p)
                    w.writerow([case,len(t),el,call,*cost])
                    fp.flush()
                u,v=[out[case+'_'+s] for s in ('uniform','mixed')]
                print(tag,case,abs(db(u[:,1:])-db(v[:,1:])).max(),flush=True)
            z=np.array([[0.,0.,.22+.1j,.23-.1j,.25+.05j],[0.,.3+.1j,.3+.1j,0.,.2+.1j]])
            angles=np.array([np.pi*1.2,np.pi*1.5,np.pi*1.8])
            full=ce(angles,z).table
            split=np.concatenate([ce(angles,z[:,j:j+1]).table for j in range(z.shape[1])],axis=2)
            out['max_table_error']=abs(full-split).max(axis=(0,1,3))
    np.savez_compressed(OUT/f'{tag}_metal.npz',**out)
    origin()
if __name__=='__main__':gather(sys.argv[1])
