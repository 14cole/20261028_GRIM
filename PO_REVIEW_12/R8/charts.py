"""Show all samples, including failures of the reference tests."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent

def plot(v,inc):
    for name,labels in [('tab',[('po','PO'),('option','Tab GHOST option')]),
        ('span9',[('T9','T9'),('F9','F9')]),('span18',[('T18','T18'),('F18','F18')]),
        ('increment',[('tab','Tab fin increment')])]:
        induced=name=='increment'
        fig,ax=plt.subplots(4,3,figsize=(14,10.5),sharex=True,
                           gridspec_kw={'height_ratios':[1.3,1,1.3,1]})
        colors=['#ac400e','#006e70']
        for j,el in enumerate([-60,0,60]):
            for i,pol in enumerate(['VV','HH']):
                t,r=ax[2*i:2*i+2,j]
                t.set_title(f'{pol}    {el:+d}° elevation',size=11)
                for b in [t,r]:
                    b.set_xlim(-2,360)
                    b.set_xticks(np.arange(0,361,60))
                    b.tick_params(labelsize=8)
                    b.grid(alpha=.16)
                    b.spines[['top','right']].set_visible(False)
                if j==0:
                    t.set_ylabel('Level (dBsm)')
                    r.set_ylabel('Difference (dB)')
                if i==1:r.set_xlabel('Azimuth (degrees)')
                d=inc if induced else v[v.method=='po']
                q=d[(d.el_deg==el)&(d.pol==pol)].sort_values('az_deg')
                x=q.az_deg.to_numpy()
                if induced:
                    levels=q.filter(regex='_increment_dBsm$')
                    assert levels.shape[1]==6
                    lo,hi,y=levels.min(1),levels.max(1),q.F871_increment_dBsm
                else:lo,hi,y=q.low_dBsm,q.high_dBsm,q.ref_dBsm
                t.fill_between(x,lo.to_numpy(),hi.to_numpy(),color='#9fadc0',alpha=.6)
                t.plot(x,y,c='#192e45',lw=1.65)
                r.axhspan(-3,3,color='#eff4f5')
                r.axhline(0,color='#192e45',lw=.75)
                for val in [-3,3]:r.axhline(val,color='#8998ab',lw=.8,ls='--')
                for (method,label),co in zip(labels,colors):
                    if induced:u=q.tab_inc_dBsm.to_numpy()
                    else:
                        u=v[(v.method==method)&(v.el_deg==el)&(v.pol==pol)].sort_values('az_deg').level_dBsm.to_numpy()
                    t.plot(x,u,c=co,lw=1.15)
                    e=u-y.to_numpy()
                    r.plot(x,e,c=co,lw=1.1)
                    for mask,mark in [(q.six,'o'),(q.joint,'D')]:
                        r.scatter(x[mask],e[mask],color=co,s=8 if mark=='o' else 21,marker=mark,edgecolors='white',lw=.3,zorder=4)
        keys=[Line2D([],[],color='#192e45',label='F871'),Patch(color='#9fadc0',label='Six controls')]
        keys.extend(Line2D([],[],color=c,label=l) for (_,l),c in zip(labels,colors))
        keys.extend(Line2D([],[],color='#495d73',ls='',marker=m,label=l,ms=5) for m,l in [('o','Total within 0.5 dB'),('D','All three within 0.5 dB')])
        fig.legend(handles=keys,loc='upper center',bbox_to_anchor=(.5,.965),ncol=len(keys),frameon=False,fontsize=10)
        fig.suptitle('10 GHz    •    Drawing A    •    '+('Complex fin increment' if induced else 'Whole vehicle')+'    •    Differences from F871',size=14,y=.997)
        fig.tight_layout(rect=(0,.005,1,.94),h_pad=1.0,w_pad=1.2)
        fig.savefig(HERE/(name+'.png'),dpi=145)
        plt.close(fig)
