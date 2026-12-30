"""Unwrap the conical wall and mark the two physical strips being subdivided."""
from records import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
def draw():
    fig,ax=plt.subplots(3,2,figsize=(12.5,8),sharey=True,layout='constrained')
    with np.load(HERE/'surfaces.npz') as a:
        for n in (1,2,3):
            t=a[f's{n}_std'][:-3456]
            az=np.degrees(np.arctan2(t[:,:,1],t[:,:,0]))
            z=t[:,:,2]*1000
            coords=np.stack([z,az],axis=2)[:,[0,1,2,0]]
            close=(az.min(1)<24)&(az.max(1)>0)&(np.ptp(az,axis=1)<10)
            for j,(start,end,join,outer) in enumerate([(38.1,67.25,38.1,50.8),(186.75,215.9,215.9,203.2)]):
                part=((z.max(1)<=50.800001) if j==0 else (z.min(1)>=203.199999))
                q=ax[n-1,j]
                q.axvspan(min(join,outer),max(join,outer),color='#e3edf8')
                q.add_collection(LineCollection(coords[close&~part],colors='#828b97',lw=.9))
                q.add_collection(LineCollection(coords[close&part],colors='#175899',lw=1.2))
                q.axvline(join,color='#cc5827',lw=2)
                q.set(xlim=(start-1.4,end+1.4),ylim=(0,24),yticks=[0,6,12,18,24])
                if n==1:q.set_title(('Aft' if j==0 else 'Forward')+' end of first fin',size=12)
                if n==3:q.set_xlabel('Axial station (mm)')
                if j==0:q.set_ylabel(f'{12.7/n:.3f} mm step\nAngle (degrees)')
                q.spines[['top','right']].set_visible(False)
    fig.legend(handles=[Line2D([0],[0],color='#cc5827',lw=2,label='Circular interface'),
                Patch(facecolor='#e3edf8',ec='#175899',label='Wall strip'),
                Line2D([0],[0],color='#828b97',label='Unchanged wall')],
              loc='outside upper center',frameon=False,ncol=3)
    fig.savefig(HERE/'strips.png',dpi=144)
    plt.close(fig)
if __name__=='__main__':draw()
