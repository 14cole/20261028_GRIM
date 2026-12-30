"""Plots of levels, signed errors and sensitivity for 10 GHz drawing A."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.colors import to_rgb
from matplotlib.patches import Patch
HERE=Path(__file__).resolve().parent
EL=(-60,0,60)
POL=('VV','HH')
INK='#182d43'
AMBER='#be501c'
GREEN='#007969'
VIOLET='#7558a7'
LABELS={'po':'PO','option':'Tab GHOST option','T9':'Original diagonals, 9 cells',
        'F9':'Reversed diagonals, 9 cells','T18':'Original diagonals, 18 cells',
        'F18':'Reversed diagonals, 18 cells'}

def panel():
    return plt.subplots(4,3,figsize=(14.5,9.8),layout='constrained',sharex=True,
                        gridspec_kw=dict(height_ratios=[1.32,1,1.32,1]))

def axes(ax,title,top,below):
    for i,pol in enumerate(POL):
        for j,el in enumerate(EL):
            a,b=ax[2*i:2*i+2,j]
            a.set_title(f'10 GHz   {pol}    {el:g}° elevation    {title}',fontsize=10)
            for z in (a,b):
                z.tick_params(labelsize=9)
                z.grid(alpha=.18)
                z.set_xticks(range(0,361,60));z.set_xlim(-2,360)
                z.spines[['top','right']].set_visible(False)
            if j==0:
                a.set_ylabel(top);b.set_ylabel(below)
            if i==1:b.set_xlabel('Azimuth (degrees)')

def slice_cut(d,pol,el):
    x=d[(d.el_deg==el)&(d.pol==pol)]
    assert len(x)==72 and x.az_deg.is_monotonic_increasing
    return x

def save(fig,key,handles):
    fig.legend(handles=handles,loc='outside upper center',ncol=len(handles),frameon=False,fontsize=10)
    fig.savefig(HERE/(key+'.png'),dpi=125)
    plt.close(fig)

def level_figure(s,d,x,cases,key,grids):
    fig,ax=panel()
    controls=key=='controls'
    inc=key=='increment'
    refname=grids[-1]+(' increment' if inc else '')
    shaded='Three-grid range'
    labels={'increment':'Tab increment',**LABELS}
    legend=[Line2D([0],[0],color=INK,lw=2.2,label=refname),
            Patch(facecolor='#bdc9d6',alpha=.55,label=shaded)]
    for i,pol in enumerate(POL):
        for j,el in enumerate(EL):
            a,b=ax[2*i:2*i+2,j]
            t=slice_cut(x if inc else s,pol,el)
            az=t.az_deg.to_numpy()
            names=[k+('_inc' if inc else '')+'_dBsm' for k in grids]
            q=t[names].to_numpy()
            nominal=q[:,-1]
            keep=(q.max(1)-q.min(1))<=.5
            a.fill_between(az,q.min(1),q.max(1),color='#bdc9d6',alpha=.55)
            a.plot(az,nominal,color=INK,lw=2.2)
            a.scatter(az[~keep],nominal[~keep],marker='x',s=22,lw=1,color=INK,zorder=4)
            threshold=.5 if controls else 3
            b.axhspan(-threshold,threshold,color='#e0f0ec')
            b.axhline(0,lw=.8,color=INK)
            for k,method in enumerate(cases):
                color,style=[(AMBER,'--'),(GREEN,'-.'),(VIOLET,':')][k]
                if controls:
                    y=t[method+'_dBsm'].to_numpy()
                elif inc:
                    y=t.tab_inc_dBsm.to_numpy()
                else:
                    y=slice_cut(d[d.method==method],pol,el).level_dBsm.to_numpy()
                obj,=a.plot(az,y,color=color,ls=style,lw=1.4,label=labels.get(method,method))
                b.plot(az,y-nominal,color=color,ls=style,lw=1.3)
                if i==0 and j==0:legend.append(obj)
    legend.append(Line2D([0],[0],marker='x',color=INK,ls='',label='Range > 0.5 dB'))
    axes(ax,'','Level (dBsm)','Signed difference (dB)')
    save(fig,key,legend)

def sensitivity(d):
    fig,ax=plt.subplots(6,3,figsize=(14.5,9),layout='constrained',sharex=True)
    labels=['po','option','T9','F9','T18','F18']
    states={'inside':GREEN,'high':AMBER,'low':'#2668ab','switch':'#dcaa31','straddle':VIOLET}
    for i,pol in enumerate(POL):
        for j,el in enumerate(EL):
            for k in range(3):
                a=ax[3*i+k,j]
                if k==0:
                    a.set_title(f'10 GHz    {pol}    {el:g}° elevation',fontsize=11)
                pixels=np.empty((len(labels),72,3))
                pixels[:]=to_rgb('#f1f2f4')
                for h,name in enumerate(labels):
                    t=slice_cut(d[d.method==name],pol,el)
                    code=t.status if k!=2 else t.expanded_status
                    for status,color in states.items():
                        take=(code==status)
                        if k==0:take=take&t.screened
                        pixels[5-h,take]=to_rgb(color)
                a.imshow(pixels,extent=[-2.5,357.5,-.5,5.5],origin='lower',aspect='auto',interpolation='nearest')
                a.hlines(np.arange(.5,5),-2.5,357.5,color='white',lw=1)
                a.set_yticks(range(len(labels)),['F18','T18','F9','T9','Option','PO'],fontsize=8)
                if j==0:a.set_ylabel(['Screened','Three grids','Ten grids'][k])
                a.set_facecolor('#f1f2f4')
                a.set_ylim(-.55,5.55);a.set_xlim(-2.5,360);a.set_xticks(range(0,361,60))
                a.tick_params(axis='y',length=0)
                a.spines[:].set_visible(False)
                if i==1 and k==2:a.set_xlabel('Azimuth (degrees)')
    legend=[Patch(facecolor=c,label=name) for c,name in zip(states.values(),
        ['All within 3 dB','All high','All low','Pass and miss','High and low misses'])]
    legend.append(Patch(facecolor='#f1f2f4',label='Excluded on top row'))
    save(fig,'sensitivity',legend)

def plot_all(s,d,x,grids):
    for key,t in [('tab',['po','option']),('span9',['T9','F9']),('span18',['T18','F18']),
                  ('controls',grids[:-1]),('increment',['increment'])]:
        level_figure(s,d,x,t,key,grids)
    sensitivity(d)
