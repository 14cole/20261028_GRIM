"""Level and signed error on all six cuts, including weak directions."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
STYLE={'L12':('#007569','-',1.6),'T12':('#a84312','--',1.1),'F12':('#5266b4','-.',1.1),
       'T':('#aa4c12','--',1.15),'Q12':('#7b498d','--',1.15),'G12':('#2867ae','-.',1.15)}
def panel(folder,series,tag,v,group):
    design=tag=='change'
    y='change_dB' if design else 'level_dBsm'
    ref='F871_change_dB' if design else 'F871_dBsm'
    ref2='S24_change_dB' if design else 'S24_dBsm'
    fig,ax=plt.subplots(6,2,figsize=(13.4,14.4),sharex=True,height_ratios=[1.25,1]*3)
    for row,e in enumerate([-60,0,60]):
        for col,p in enumerate(['VV','HH']):
            top,bot=ax[row*2:row*2+2,col]
            s=v[(v.el_deg==e)&(v.pol==p)]
            base=s[s.method=='L12']
            assert len(base)==72
            top.fill_between(base.az_deg,base[ref],base[ref2],color='#afbdcb',alpha=.6)
            top.plot(base.az_deg,base[ref],color='#1b2d44',lw=1.7,label='F871')
            bot.axhspan(-3,3,color='#d8e8e6',alpha=.48)
            bot.axhline(0,color='#152743',lw=.6)
            if design:top.axhline(0,color='#152743',lw=.65)
            for m in group:
                color,ls,lw=STYLE[m]
                q=s[s.method==m]
                top.plot(q.az_deg,q[y],color=color,ls=ls,lw=lw,label=m)
                bot.plot(q.az_deg,q.F871_error_dB,color=color,ls=ls,lw=lw)
                if design and m=='L12':
                    a=q[q.eligible&~q.F871_right]
                    top.scatter(a.az_deg,a[y],s=48,facecolors='none',edgecolors='#cf3030',linewidth=1.15,zorder=6)
            top.set_title(f'{e:+d}°   {p}',loc='left',size=11,pad=3)
            for axis,unit in [(top,'B − A (dB)' if design else 'Level (dBsm)'),(bot,'Error (dB)')]:
                axis.grid(alpha=.16);axis.set_ylabel(unit)
                axis.spines[['top','right']].set_visible(False)
                axis.set_xticks(np.arange(0,361,45));axis.set_xlim(0,360)
            if row==2:bot.set_xlabel('Azimuth (degrees)')
    heading='Design change' if design else 'Drawing '+tag
    fig.suptitle(heading+'  ·  cylindrical aft section at 10 GHz  ·  '+series.replace('_',' '),y=.991,fontsize=16)
    fig.legend(*ax[0,0].get_legend_handles_labels(),ncol=5,loc='upper center',frameon=False,bbox_to_anchor=(.5,.973))
    fig.tight_layout(rect=(0,0,1,.955),h_pad=.8)
    fig.savefig(folder/(tag+'_'+series+'.png'),dpi=137)
    plt.close(fig)
def draw(folder,d,p):
    for series,group in [('parent_bases',['T12','F12','L12']),('other_spaces',['Q12','G12','L12']),('previous_T',['T','L12'])]:
        for case in 'AB':panel(folder,series,case,d[d.case==case],group)
        panel(folder,series,'change',p,group)
