"""Complete fields, paired order, residual field and harmonic differences."""
import matplotlib
matplotlib.use('Agg')
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

INK='#192f49'
RED='#ab391e'
TEAL='#087565'
F=[10000.,10000.028]
EL=[-60,0,60]

def levels(t,field,title,here):
    fig,ax=plt.subplots(4,3,sharex=True,figsize=(15.5,10),layout='constrained')
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate(EL):
            a,b=ax[2*i:2*i+2,j]
            a.set_title(f'{pol}    {el:+d}° elevation    {title}',fontsize=11)
            for k,f in enumerate(F):
                d=t[(t.MHz==f)&(t.pol==pol)&(t.el_deg==el)&(t.component==field)].sort_values('az_deg')
                assert len(d)==72
                for r,grid in enumerate(['C12','E12','Q346']):
                    color=[INK,TEAL,RED][r]
                    marker=['o','s','D'][r]
                    mark=(6*k+2*r,12)
                    for axis,key in [(a,'_dBsm'),(b,'_dB')]:
                        if axis==b and r==0:continue
                        axis.plot(d.az_deg,d[grid+key],color=color,marker=marker,mfc='white' if k==0 else color,
                            ls='--' if k==0 else '-',lw=1.1,ms=5,markevery=mark,zorder=3-r)
            b.axhline(0,lw=.7,color=INK)
            for u in (a,b):
                lo,hi=u.get_ylim()
                mid=(lo+hi)/2
                if hi-lo<.02:u.set_ylim(mid-.01,mid+.01)
                u.set_xlim(-4,360);u.set_xticks(np.arange(0,361,60))
                u.ticklabel_format(axis='y',useOffset=False)
                u.grid(alpha=.2)
            for limit in (-3,3):
                if b.get_ylim()[0]<limit<b.get_ylim()[1]:b.axhline(limit,color='#a4afbd',lw=.9,ls=':')
            if j==0:
                a.set_ylabel('Level (dBsm)')
                b.set_ylabel('Difference from C12 (dB)')
            if i:b.set_xlabel('Azimuth (degrees)')
    labels=[Line2D([],[],color=color,marker=mark,label=label) for color,mark,label in
        [(INK,'o','C12 combined'),(TEAL,'s','E12 electric'),(RED,'D','Q346 polygon')]]
    labels.extend([Line2D([],[],color='#535961',ls='--',marker='o',mfc='white',label='10.000000 GHz'),
                   Line2D([],[],color='#535961',ls='-',marker='o',label='10.000028 GHz')])
    fig.legend(handles=labels,loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(here/(field+'.png'),dpi=135)
    plt.close(fig)

def plot(t,order,here):
    for k,name in [('total','Complete'),('pair','±6 contribution'),('remaining','All except ±6')]:
        levels(t,k,name,here)
    fig,ax=plt.subplots(2,3,sharex=True,figsize=(14,7),layout='constrained')
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate(EL):
            b=ax[i,j]
            b.set_title(f'0° azimuth     {pol}     {el:+d}° elevation')
            for k,f in enumerate(F):
                x=order[(order.pol==pol)&(order.el_deg==el)&(order.MHz==f)]
                b.plot(x.m,x.Q346_error_mm,lw=1.3,color=(TEAL,RED)[k],marker=('o','s')[k],
                    ms=(5,3)[k],mfc='white' if not k else RED,label=f'{f/1000:.6f} GHz')
            b.axvline(6,lw=1,ls='--',color=INK)
            b.grid(alpha=.2)
            b.set_xlim(-.5,48.5);b.set_xticks(np.arange(0,49,6));b.set_ylim(bottom=0)
            if j==0:b.set_ylabel('Complex difference from C12 (mm)')
            if i:b.set_xlabel('Absolute angular order')
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=2,frameon=False)
    fig.savefig(here/'orders.png',dpi=135)
    plt.close(fig)
