"""Azimuth traces for all cases, including weak levels and unqualified looks."""
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from pairs18 import *

def figures(folder,d):
    # One sheet per current space and frequency. The paired return is the
    # level C minus the level A. No filter suppresses any trial or control.
    for tag,freq in FREQ.items():
        for method in BASES:
            q=d[(d.tag==tag)&(d.method==method)]
            fig,ax=plt.subplots(6,2,figsize=(13.6,14.9),sharex=True,
                         height_ratios=[1.16,1]*3)
            fig.suptitle(f'Drawing C minus A   ·   {method}   ·   {freq:.4f} GHz',fontsize=16,y=.991)
            for i,el in enumerate([-60,0,60]):
                for j,pol in enumerate(['VV','HH']):
                    x=q[(q.el_deg==el)&(q.pol==pol)]
                    u=x[x.variant=='plain']
                    v=x[x.variant=='W1']
                    equal(u.az_deg,v.az_deg)
                    a,b=ax[2*i:2*i+2,j]
                    a.set_title(f'{el:+d}°   {pol}',loc='left',fontsize=11,pad=4)
                    az=u.az_deg.to_numpy()
                    a.axhline(0,color='#7d8b98',lw=.7)
                    a.plot(az,u.ordinary_change_dB,color='#162834',lw=1.8,label='Q246 ordinary')
                    a.plot(az,u.fit_change_dB,color='#7870a8',lw=1.2,ls=':',label='Q246 interior fit')
                    b.axhspan(-3,3,color='#e5f3ef')
                    b.axhline(0,color='#73818e',lw=.72)
                    for t,c,style,lab in [(u,'#ba4c15','--','Trial plain'),(v,'#007067','-','Trial W1')]:
                        a.plot(az,t.change_dB,c=c,ls=style,lw=1.22,label=lab)
                        b.plot(az,t.ordinary_error_dB,c=c,ls=style,lw=1.22)
                    a.set_ylabel('C − A (dB)')
                    b.set_ylabel('Error vs ordinary (dB)')
                    for w in [a,b]:
                        w.set_xticks(np.arange(0,361,45))
                        w.set_xlim(0,360)
                        w.grid(alpha=.17)
                        w.spines[['right','top']].set_visible(False)
                    if i==2:b.set_xlabel('Azimuth (degrees)')
            fig.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',ncol=4,
                       frameon=False,bbox_to_anchor=(.5,.974))
            fig.tight_layout(rect=(0,0,1,.956),h_pad=.7)
            fig.savefig(folder/f'{tag}_{method}.png',dpi=125)
            plt.close(fig)
