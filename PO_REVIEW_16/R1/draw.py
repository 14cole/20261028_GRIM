"""Preserve every sampled azimuth. Lines connect samples for display."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

def frame(title):
    fig,ax=plt.subplots(6,2,figsize=(13.2,14.9),sharex=True,height_ratios=[1.12,1]*3)
    fig.suptitle(title,y=.989,size=15)
    return fig,ax
def axes(ax,row,col,e,p,upper,lower):
    top,bot=ax[2*row:2*row+2,col]
    top.set_title(f'{e:+d}°  {p}',loc='left',pad=3,size=11)
    for a,lab in [(top,upper),(bot,lower)]:
        a.set_ylabel(lab);a.grid(alpha=.15)
        a.spines[['top','right']].set_visible(False)
        a.set_xticks(np.arange(0,361,45));a.set_xlim(0,360)
    if row==2:bot.set_xlabel('Azimuth (degrees)')
    return top,bot

def finish(fig,ax,path):
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',ncol=6,
               bbox_to_anchor=(.5,.973),frameon=False)
    fig.tight_layout(rect=(0,0,1,.956),h_pad=.7)
    fig.savefig(path,dpi=134);plt.close(fig)
colors=['#2751a0','#d16b13','#913675','#00756a','#846339']
def level(path,title,d,group,ref='F871'):
    fig,ax=frame(title)
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            top,bot=axes(ax,i,j,el,pol,'Level (dBsm)','Difference (dB)')
            s=d[(d.el_deg==el)&(d.pol==pol)]
            q=s[s.method==group[0]]
            top.plot(q.az_deg,q.ref_dBsm,color='#162332',lw=1.85,label=ref)
            if 'S24_dBsm' in q:top.fill_between(q.az_deg,q.ref_dBsm,q.S24_dBsm,color='#b3bfce',alpha=.5)
            bot.axhspan(-3.,3.,color='#e4f1ee',alpha=.82,zorder=-3)
            bot.axhline(0.,lw=.65,color='#61788f')
            for n,k in enumerate(group):
                q=s[s.method==k];assert len(q)==72
                style=dict(color=colors[n],lw=1.2,ls=['--',':','-.','-','--'][n])
                if n==len(group)-1:style.update(ls='-',lw=1.45,color='#00756a')
                top.plot(q.az_deg,q.level_dBsm,label=k,**style)
                bot.plot(q.az_deg,q.delta_dB,**style)
    finish(fig,ax,path)
def root(path,title,d):
    fig,ax=frame(title)
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            top,bot=axes(ax,i,j,el,pol,'Level error (dB)','Root difference (%)')
            s=d[(d.el_deg==el)&(d.pol==pol)]
            top.axhspan(-3,3,color='#dfede9',alpha=.7)
            for k,col in zip(['T12','L12','G12'],['#2751a0','#bd5016','#00756a']):
                q=s[s.method==k]
                top.plot(q.az_deg,q.delta_dB,label=k,color=col,lw=1.25)
                bot.plot(q.az_deg,100*q.F871_r18,color=col,lw=1.25)
            bot.plot(q.az_deg,100*q.plain_span_r18,color='#344150',lw=1.1,ls='--')
            bot.set_ylim(bottom=0)
    finish(fig,ax,path)
def figures(folder,d,case,half):
    label=case+'  ·  '+('half taper' if half else 'original taper')+'  ·  10 GHz'
    for k in 'TLG':
        for name,grids in [('ladder',['3','6','8','10','12']),('center',['8c','10c','12'])]:
            sub=[k+g for g in grids]
            if all(m in set(d.method) for m in sub):
                level(folder/(case+'_'+k+'_'+name+'.png'),label+'  ·  '+k+'  ·  '+('ends first' if name=='ladder' else 'middle first'),d,sub)
    root(folder/(case+'_roots.png'),label+'  ·  12 intervals  ·  dashed line shows the reference span step',d)
