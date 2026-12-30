"""Paired changes of total level in the second fin design."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
HERE=Path(__file__).resolve().parent

def plot(p):
    v=p[p.field=='amp']
    fig,ax=plt.subplots(4,3,figsize=(14,10),layout='constrained',sharex=True,
                        gridspec_kw={'height_ratios':[1.3,1,1.3,1]})
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate([-60,0,60]):
            q=v[(v.el_deg==el)&(v.pol==pol)].sort_values('az_deg')
            x=q.az_deg.to_numpy()
            a,b=ax[2*i:2*i+2,j]
            a.set_title(f'10 GHz    {pol}    {el}° elevation    B − A')
            b.axhspan(-3,3,color='#e9f2f4')
            for target in (a,b):
                target.axhline(0,lw=.7,color='#6f7983')
                target.grid(alpha=.2);target.set_xlim(-2,360)
                target.set_xticks(np.arange(0,361,60))
                target.tick_params(labelsize=8)
            if j==0:
                a.set_ylabel('Level change (dB)')
                b.set_ylabel('Difference from F871 (dB)')
            if i==1:b.set_xlabel('Azimuth (degrees)')
            for method,label,c,ls in [('po','Tab PO','#af4a19','-'),('option','Tab GHOST option','#03765e','-'),
                    ('S24','S24','#8a508d','--'),('F871','F871','#162f47','-')]:
                y=q[method+'_change_dB'].to_numpy()
                a.plot(x,y,c=c,ls=ls,lw=1.2,label=label)
                if method=='F871':
                    a.scatter(x[q.eligible],y[q.eligible],s=20,c=c,edgecolors='white',linewidths=.4,
                              zorder=5,label='Eligible sign')
                else:
                    b.plot(x,y-q.F871_change_dB.to_numpy(),c=c,ls=ls,lw=1.2)
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/'change.png',dpi=145)
    plt.close(fig)
