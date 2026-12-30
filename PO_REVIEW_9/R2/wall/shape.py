"""Measure the diagonal separation on each wall and fin quadrilateral."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent

def diagonals(t):
    f=t.reshape(-1,2,3,3)
    a,b=f[:,0],f[:,1]
    shared=(a[:,:,None,:]==b[:,None,:,:]).all(-1).any(-1)
    assert np.all(shared.sum(1)==2)
    return a[shared].reshape(-1,2,3)

def measures(x,y):
    a,b=diagonals(x)*1000,diagonals(y)*1000
    d=a[:,0]-b[:,0]
    M=np.stack([a[:,1]-a[:,0],b[:,0]-b[:,1]],axis=-1)
    MT=M.transpose(0,2,1)
    uv=np.linalg.solve(MT@M,-MT@d[:,:,None])
    assert uv.min()>0 and uv.max()<1
    norm=lambda z:np.linalg.norm(z,axis=1)
    gap=norm(d+(M@uv)[:,:,0])
    current=np.full(len(a),'inner')
    current[-1728:]='fins'
    z=x.reshape(-1,6,3)[:,:,2]
    outer=(z.max(1)<.05080001)|(z.min(1)>.20319999)
    current[outer&(current!='fins')]='strip'
    return pd.DataFrame(dict(surface=current,original_mm=norm(M[:,:,0]),reversed_mm=norm(M[:,:,1]),
                            original_fraction=uv[:,0,0],reversed_fraction=uv[:,1,0],gap_mm=gap))

def draw(x,y):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    fig,axs=plt.subplots(1,2,figsize=(12.2,4.4),sharey=True,layout='constrained')
    c,s=np.cos(np.pi/15),np.sin(np.pi/15)
    for t,ax,name in [(x,axs[0],'Original fin'),(y,axs[1],'Reversed fin')]:
        a=t[-3456:-2592]*1000
        side=a@np.array([-s,c,0.])
        f=a[(side>1.5).all(axis=1)]
        assert len(f)==324
        p=np.stack([f[:,:,2],f@np.array([c,s,0.])],axis=2)
        end=p[:,[0,1,2,0]]
        ax.add_collection(LineCollection(end,colors='#b5c4d3',lw=1.15))
        lines=diagonals(f)
        length=np.linalg.norm(lines[:,0]-lines[:,1],axis=1)
        over=length>14.9896229
        q=np.stack([lines[:,:,2],lines@np.array([c,s,0.])],axis=2)
        for mask,color in [(~over,'#155b8f'),(over,'#c45421')]:
            ax.add_collection(LineCollection(q[mask],colors=color,lw=1.3))
        ax.set(xlabel='Axial station (mm)',xlim=(9,210),ylim=(67,174),title=f'{name}   /   {over.sum()} of 162 diagonals over half a wavelength')
        ax.set_aspect('equal',adjustable='box')
        ax.spines[['right','top']].set_visible(False)
    axs[0].set_ylabel('Distance along fin centerline (mm)')
    fig.savefig(HERE/'face.png',dpi=145)
    plt.close(fig)
if __name__=='__main__':
    with np.load(HERE.parent/'surfaces.npz') as f:
        x,y=f['s3_std'],f['s3_reverse']
        af=measures(x,y)
        af.to_csv(HERE/'panels.csv',index=False)
        draw(x,y)
