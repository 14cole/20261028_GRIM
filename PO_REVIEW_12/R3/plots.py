"""Azimuth cuts and the contribution from signed angular pairs."""
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
HERE=Path(__file__).resolve().parent
COLORS={'CFIE':'#111111','B527':'#7d8298','F641':'#a6660b','F756':'#7536b1','F871':'#006871',
        'B657':'#c33b43','B789':'#3a5bdb','B922':'#288722','C775':'#2465b2','O623':'#db683c','A905':'#b73543'}

def curves(d,names,path):
    fig,axes=plt.subplots(6,3,figsize=(14,10),layout='constrained',sharex=True)
    for i,pol in enumerate(('VV','HH')):
        for j,el in enumerate((-60,0,60)):
            a=axes[i*3:i*3+3,j]
            a[0].set_title(f'10 GHz   {pol}  {el:g}° elevation')
            x=d[(d.pol==pol)&(d.el_deg==el)]
            y=x[x.grid==names[0]]
            a[1].axhspan(-.5,.5,color='#def3ec')
            for ax,q in zip(a,[y.smooth_dBsm,np.zeros(len(y)),np.zeros(len(y))]):
                ax.plot(y.az_deg,q,color=COLORS['CFIE'],lw=1.8,label='Smooth CFIE')
            a[0].fill_between(y.az_deg,y.minimum_dBsm,y.maximum_dBsm,color='#909498',alpha=.2)
            for k,name in enumerate(names):
                y=x[x.grid==name]
                for ax,col in zip(a,['level_dBsm','delta_dB','phase_deg']):
                    ax.plot(y.az_deg,y[col],ls=['-','--',':','-.'][k%4],color=COLORS[name],lw=1.7,label=name)
            for ax,label in zip(a,['Level (dBsm)','Difference (dB)','Phase difference (deg)']):
                if not j:ax.set_ylabel(label)
                ax.set_xticks(np.arange(0,361,60))
                ax.set_xlim(0,360)
                ax.ticklabel_format(axis="y",style="plain",useOffset=False)
                ax.grid(alpha=.2)
            a[2].set_xlabel('Azimuth (deg)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=len(names)+1,frameon=False)
    fig.savefig(HERE/path,dpi=125);plt.close(fig)

def harmonics(d):
    fig,axes=plt.subplots(2,2,figsize=(12,6),layout='constrained')
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate((-60,60)):
            ax=axes[i,j]
            ax.set_title(f'10 GHz    {pol}    0° azimuth, {el:g}° elevation')
            x=d[(d.pol==pol)&(d.el_deg==el)&(d.order<=18)]
            for a,b,c in [('B527','F871','#006871'),('F871','B922','#a03928'),('F756','F871','#7536b1')]:
                y=x[(x.first==a)&(x.second==b)]
                ax.plot(y.order,y.shift_mm,lw=1.5,color=c,marker='o',ms=3,label=f'{a} → {b}')
                ax.ticklabel_format(axis="y",style="plain",useOffset=False)
            ax.set_xticks(np.arange(0,19,2));ax.grid(alpha=.2)
            if not j:ax.set_ylabel('Magnitude of change (mm)')
            if i:ax.set_xlabel('Paired angular order')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
    fig.savefig(HERE/'orders.png',dpi=125);plt.close(fig)
