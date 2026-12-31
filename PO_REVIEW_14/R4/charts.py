"""Show signed A-to-B changes and errors for all angles and polarizations."""
from pathlib import Path
import matplotlib.pyplot as plt

def plot(z,methods,tag):
    fig,axes=plt.subplots(4,3,figsize=(15,10),layout='constrained',sharex=True)
    labels={'po':'PO','option':'GHOST option'}
    for i,p in enumerate(['VV','HH']):
        for j,e in enumerate([-60,0,60]):
            v=z[(z.pol==p)&(z.el_deg==e)]
            top,low=axes[2*i:2*i+2,j]
            top.set_title(f'10 GHz    Cone    {p}    {e:g}° elevation')
            for k,col,ls in zip(['F871','S24']+methods,['#182f46','#6687b9','#007368','#bc4716'],['-',':','--','-.']):
                top.plot(v.az_deg,v[k+'_change_dB'],color=col,label=labels.get(k,k),lw=1.45,ls=ls)
                if k in methods:
                    low.plot(v.az_deg,v[k+'_error_dB'],color=col,lw=1.3,ls=ls)
                    s=v[v.eligible]
                    low.scatter(s.az_deg,s[k+'_error_dB'],color=col,s=9)
            low.axhspan(-3,3,color='#ecf5eb')
            if j==0:
                top.set_ylabel('B minus A (dB)')
                low.set_ylabel('Error vs F871 (dB)')
            for y in (top,low):
                y.axhline(0,lw=.6,c='gray');y.grid(alpha=.2)
                y.set_xticks(range(0,361,60));y.set_xlim(-2,360)
            if i:low.set_xlabel('Azimuth (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(Path(__file__).resolve().parent/f'change_{tag}.png',dpi=145)
    plt.close(fig)
