"""Azimuth, frequency and Fourier-mode comparisons for the smooth profile."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter

EL=[-60,0,60]
POL=['VV','HH']
COLORS=['#24364d','#ca5d2a','#008579','#923f7e']

def decorate(axes):
    for a in np.ravel(axes):
        a.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
        a.grid(alpha=.22)
        a.spines[['top','right']].set_visible(False)
        a.tick_params(labelsize=8)

def azimuth(path,t,f):
    fig,axes=plt.subplots(6,3,figsize=(14,12),layout='constrained',sharex=True)
    for row,pol in enumerate(POL):
        for j,el in enumerate(EL):
            L,D,P=axes[3*row:3*row+3,j]
            x=t[(t.GHz==f)&(t.pol==pol)&(t.el_deg==el)]
            for i,(p,y) in enumerate(x.groupby('p')):
                for k,key in enumerate(['cfie_dBsm','efie_dBsm']):
                    L.plot(y.az_deg,y[key],color=COLORS[2*i+k],ls='--' if k else '-',
                           lw=1.4,label=f'{key[:4].upper()}  p = {p}')
                label=f'EFIE − CFIE  p = {p}'
                D.plot(y.az_deg,y.efie_minus_cfie_dB,label=label,color=COLORS[1+2*i],lw=1.5)
                P.plot(y.az_deg,y.efie_minus_cfie_deg,color=COLORS[1+2*i],lw=1.5)
            L.set_title(f'{f:g} GHz    {el}°    {pol}',fontsize=11)
            for a,key in ((L,'Level (dBsm)'),(D,'Difference (dB)'),(P,'Phase shift (°)')):
                if a!=L:
                    a.axhline(0,color='#929598',lw=.7)
                if j==0:
                    a.set_ylabel(key)
                a.set_xlim(0,360)
                a.set_xticks(range(0,361,60))
            if row:P.set_xlabel('Azimuth (degrees)')
    decorate(axes)
    handles=[*axes[0,0].lines,*axes[1,0].lines[:2]]
    fig.legend(handles=handles,loc='outside upper center',ncol=6,frameon=False)
    fig.savefig(path/f'azimuth_{f:g}.png',dpi=120)
    plt.close(fig)

def frequency(path,t):
    fig,axes=plt.subplots(4,3,figsize=(13,8),layout='constrained',sharex=True)
    for row,pol in enumerate(POL):
        for j,el in enumerate(EL):
            a,b=axes[2*row:2*row+2,j]
            x=t[(t.el_deg==el)&(t.pol==pol)&(t.az_deg==0)]
            for i,y in enumerate([x[x.p==8],x[x.p>8]]):
                for k,key in enumerate(['cfie','efie']):
                    label=f'{key.upper()}, '+('coarser' if not i else 'finer')
                    for ax,suffix in ((a,'_dBsm'),(b,'_phase_deg')):
                        ax.plot(y.GHz,y[key+suffix],marker=['o','s','^','x'][2*i+k],ms=6,
                                fillstyle='none',linestyle='none',color=COLORS[2*i+k],label=label)
            a.set_title(f'{el}°    {pol}',fontsize=11)
            if not j:
                a.set_ylabel('Level (dBsm)')
                b.set_ylabel('Phase (°)')
            b.set_xticks([9.95,10.,10.05])
            b.set_xlim(9.934,10.066)
            if row:b.set_xlabel('Frequency (GHz)')
    decorate(axes)
    fig.legend(handles=axes[0,0].lines,loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(path/'frequency.png',dpi=125)
    plt.close(fig)

def modes(path,m):
    fig,axes=plt.subplots(3,3,figsize=(14,8),layout='constrained',sharex=True)
    cases=[(9.95,10),(10.,8),(10.,12),(10.05,10)]
    for j,el in enumerate(EL):
        for i,(f,p) in enumerate(cases):
            y=m[(m.GHz==f)&(m.p==p)&(m.el_deg==el)]
            for k,pol in enumerate(POL):
                a=axes[k,j]
                x=y[y.pol==pol]
                a.semilogy(x.m,x.delta_mm,marker='.',lw=1.2,color=COLORS[i],label=f'{f:g} GHz   p = {p}')
                a.set_title(f'{el}°    {pol}',fontsize=11)
                if not j:a.set_ylabel('|EFIE − CFIE|  (mm)')
        f=[9.95,10.,10.05][j]
        b=axes[2,j]
        b.set_title(f'{f:g} GHz',fontsize=11)
        for p in sorted(m[m.GHz==f].p.unique()):
            x=m[(m.GHz==f)&(m.p==p)&(m.el_deg==0)&(m.pol=='HH')]
            for k,tag in enumerate(['cfie','efie']):
                b.semilogy(x.m,x[tag+'_cond'],color=COLORS[k+2*int(p!=8)],lw=1.15,
                           label=f'{tag.upper()} p = {int(p)}')
        b.set_xticks([0,5,9,15,20,25,30,33])
        b.set_xlabel('Absolute angular order')
        b.legend(frameon=False,fontsize=8,ncol=2)
        if not j:b.set_ylabel('Condition estimate')
    for a in axes.flat:
        a.axvline(9,lw=.6,ls=':',color='#525862')
        a.set_xlim(-.5,33.5)
        a.grid(alpha=.22)
        a.spines[['top','right']].set_visible(False)
    fig.legend(handles=axes[0,0].lines[:4],loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(path/'modes.png',dpi=120)
    plt.close(fig)

def shellplot(path,s):
    fig,axes=plt.subplots(6,3,figsize=(14,12),layout='constrained',sharex=True)
    for row,pol in enumerate(POL):
        for j,el in enumerate(EL):
            L,D,P=axes[3*row:3*row+3,j]
            x=s[(s.pol==pol)&(s.el_deg==el)]
            for i,(key,y) in enumerate(x.groupby('shell',sort=False)):
                L.plot(y.az_deg,y.shell_dBsm,lw=1.25,color=COLORS[i],label=key)
                D.plot(y.az_deg,y.shell_minus_efie_dB,color=COLORS[i])
                P.plot(y.az_deg,y.shell_minus_efie_deg,color=COLORS[i])
            L.plot(y.az_deg,y.efie_dBsm,lw=1,ls='--',color='black',label='Smooth EFIE  p = 12')
            L.set_title(f'10 GHz    {el}°    {pol}',fontsize=11)
            for a,key in ((L,'Level (dBsm)'),(D,'Shell − smooth (dB)'),(P,'Phase shift (°)')):
                if a!=L:a.axhline(0,color='#929598',lw=.7)
                if j==0:a.set_ylabel(key)
                a.set_xlim(0,360)
                a.set_xticks(range(0,361,60))
            if row:P.set_xlabel('Azimuth (degrees)')
    decorate(axes)
    fig.legend(handles=axes[0,0].lines,loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(path/'shell.png',dpi=120)
    plt.close(fig)

def plot(path,t,m,s):
    for f in sorted(t.GHz.unique()):azimuth(path,t,f)
    frequency(path,t)
    modes(path,m)
    shellplot(path,s)
