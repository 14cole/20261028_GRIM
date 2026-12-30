"""Additional numerical perturbations. Compare to the actual runs before scoring."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'R1'),str(Path(sys.argv[1]).resolve())]
from fields import ROOT,AZ,EL,FREQ,np
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
from runpo import model,m,radar_frame_basis

def run(shape,mode):
    t=m.to_axis_frame(model(shape,2 if mode=='refined' else 1))
    body=m.MeshBody(m.MeshShape(t),bounces=(1 if mode in ['single','surface'] else None))
    look,basis=radar_frame_basis(AZ,EL,90)
    f=FREQ*(1.01 if mode=='freq' else 1)
    edge=body.edges_at(f)
    if mode=='surface':
        assert not len(edge.low.height)
        edge=edge._replace(share=np.zeros_like(edge.share))
    y=body.fields(look,f,workers=1,edges=edge)
    tensor=y[:,:,[0,2,2,1]].reshape(len(AZ),len(f),2,2)
    z=np.einsum('nai,nfab,nbj->fnij',basis,tensor,basis).diagonal(axis1=2,axis2=3)
    if mode=='check':
        gap=abs(z-np.load(HERE.parent/'R1'/(shape+'_PO.npy'))).max()
        print(shape,'max complex discrepancy (m)',gap,flush=True)
        assert gap<1e-9
    else:
        np.save(HERE/f'{shape}_{mode}.npy',z)
if __name__=='__main__':
    for shape in ['four','wing']:
        for mode in ['check','single','surface','refined','freq']:
            run(shape,mode)
            print(shape,mode,flush=True)
