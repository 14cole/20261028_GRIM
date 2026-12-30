"""Display the sampled levels and the small differences without a common scale."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
HERE=Path(__file__).resolve().parent
EL=[-60,0,60]
POL=['VV','HH']
COLORS=['#122f48','#d25813','#007361','#8e4999','#2589c4']
SYMBOL=['o','s','^','v','D']
NAMES={'original':'Full C8','full_M12':'Full M12','insert_C12':'Insert C12',
       'insert_E12':'Insert E12','insert_M16':'Insert M16','M16':'M16','E12':'E12','C12':'C12'}
def style(a):
    a.grid(color='#b5c3cb',alpha=.32)
    a.tick_params(labelsize=9)
    a.spines[['top','right']].set_visible(False)
    a.ticklabel_format(axis='y',style='plain',useOffset=False)
    a.yaxis.set_major_locator(plt.MaxNLocator(4))
    a.set_axisbelow(True)

def chart(d,tags,kind):
    # For a round body all plotted levels are constant in azimuth. Separate
    # panels for each frequency keep even the small differences visible.
    for f in sorted(d.MHz.unique()):
        t=d[d.MHz==f]
        fig,axs=plt.subplots(4,3,figsize=(15.5,10.4),sharex=True)
        fig.suptitle(f'{f:.2f} MHz    •    '+('Smooth order pair ±6' if kind=='pair' else 'Full response and single-pair substitutions'),
                      fontsize=15,y=.995)
        for i,p in enumerate(POL):
            for j,e in enumerate(EL):
                up,lo=axs[2*i:2*i+2,j]
                up.set_title(f'{p}    {e}° elevation',size=11)
                for ax in [up,lo]:
                    style(ax)
                    ax.set_xlim(0,355)
                    ax.set_xticks([0,60,120,180,240,300,355])
                for h,tag in enumerate(tags):
                    g=t[(t.method==tag)&(t.el_deg==e)&(t.pol==p)].sort_values('az_deg')
                    assert len(g)==72
                    x=g.az_deg.to_numpy()
                    for ax,y in [(up,g.dBsm),(lo,g.delta_dB)]:
                        ax.plot(x,y,color=COLORS[h],lw=1.25,alpha=.95,zorder=2,ls='-' if h==0 else '--')
                        ax.scatter(x[h+1::len(tags)+2],y.to_numpy()[h+1::len(tags)+2],
                                   color=COLORS[h],marker=SYMBOL[h],s=23,zorder=3)
                if j==0:
                    up.set_ylabel('Level (dBsm)')
                    lo.set_ylabel('Difference from '+NAMES[tags[0]]+' (dB)')
                if i==1:lo.set_xlabel('Azimuth (degrees)')
        keys=[Line2D([],[],color=COLORS[h],marker=SYMBOL[h],label=NAMES[tag],lw=1.2) for h,tag in enumerate(tags)]
        fig.legend(handles=keys,loc='upper center',bbox_to_anchor=(.5,.97),ncol=len(tags),frameon=False)
        fig.subplots_adjust(left=.093,right=.99,bottom=.064,top=.90,wspace=.29,hspace=.49)
        fig.savefig(HERE/f'{kind}_{float(f):.2f}.png',dpi=112,pil_kwargs={'compress_level':3})
        plt.close(fig)

def sweep(d,stats,tags):
    # Each point in this panel is exactly one computed frequency.
    for key,title,unit in [('change_dB','Level change from 10 GHz','dB'),
                           ('change_deg','Phase change from 10 GHz','degrees'),
                           ('delta_dB','Level difference from C12','dB')]:
        fig,axs=plt.subplots(2,3,figsize=(14.6,6.9),sharex=True)
        fig.suptitle(f'Smooth order pair ±6    •    {title}',fontsize=15,y=.995)
        for i,p in enumerate(POL):
            for j,e in enumerate(EL):
                a=axs[i,j]
                a.set_title(f'{p}    {e}° elevation',size=11)
                style(a)
                a.set_xticks(np.linspace(-1,1,5))
                for h,tag in enumerate(tags):
                    q=d[(d.method==tag)&(d.el_deg==e)&(d.pol==p)&(abs(d.MHz-10000)<=1)]
                    a.plot(q.MHz-10000,q[key],color=COLORS[h],marker=SYMBOL[h],ms=4.5,label=tag,lw=1.4)
                if j==0:a.set_ylabel(unit)
                if i==1:a.set_xlabel('Offset from 10 GHz (MHz)')
        fig.legend(*axs[0,0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,.96),ncol=3,frameon=False)
        fig.tight_layout(rect=(0,0,1,.945))
        fig.savefig(HERE/f'{key}.png',dpi=145)
        plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(12,4.9),sharex=True)
    fig.suptitle('Smooth order pair ±6    •    Linear systems',fontsize=15,y=.99)
    for ax,key,title in zip(axs,['cond','residual'],['Estimated 1-norm condition','Relative linear residual']):
        ax.grid(color='#b5c3cb',alpha=.32)
        for h,tag in enumerate(tags):
            q=stats[(stats.name==tag)&(abs(stats.MHz-10000)<=1)]
            ax.semilogy(q.MHz-10000,q[key],color=COLORS[h],marker=SYMBOL[h],ms=4.5,label=tag,lw=1.4)
        ax.set_xticks(np.linspace(-1,1,5))
        ax.set_title(title,size=11)
        ax.set_xlabel('Offset from 10 GHz (MHz)')
        ax.spines[['top','right']].set_visible(False)
    fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,.94),ncol=3,frameon=False)
    fig.tight_layout(rect=(0,0,1,.92))
    fig.savefig(HERE/'condition.png',dpi=145)
    plt.close(fig)
