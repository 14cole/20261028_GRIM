"""Critical VV levels and the HH design comparison on the first symmetry sector."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def plot(dst,levels,pairs):
    vv=levels[(levels.el_deg==-60)&(levels.az_deg<90)&(levels.pol=='VV')]
    hh=pairs[(pairs.el_deg==-60)&(pairs.az_deg<90)&(pairs.pol=='HH')]
    fig,axes=plt.subplots(2,3,figsize=(13.8,6.8),gridspec_kw={'height_ratios':[1.25,1.]},
                          layout='constrained',sharex=True)
    colors=['#1a3855','#1b8b77','#ba552a','#75499b']
    lines=['-','--','-.',':']
    texts=['D, reference','H24, higher order','Reduced','Denser']
    choices=[('A · VV',65,vv[vv['shape']=='full']),('B · VV',60,vv[vv['shape']=='swept']),
             ('B − A · HH',30,hh)]
    for col,(title,focus,t) in enumerate(choices):
        hi,lo=axes[:,col]
        az=t.az_deg.to_numpy()
        i=np.flatnonzero(az==focus).item()
        pair=col==2
        key='_change_dB' if pair else '_dBsm'
        base=t['D'+key].to_numpy()
        if pair:mn,mx=t.all_min_dB,t.all_max_dB
        else:
            x=t[[k+key for k in ('D','C','Z20','G20','H24','Q20')]]
            mn,mx=x.min(1),x.max(1)
        hi.set_title(title,loc='left',fontweight='bold')
        for ax in [hi,lo]:
            ax.axvspan(focus-1.25,focus+1.25,color='#fce1bb',alpha=.65)
            ax.set_xticks([0,15,30,45,60,75,85])
            ax.set_xlim(0,85)
            ax.grid(alpha=.16)
            ax.spines[['right','top']].set_visible(False)
        hi.fill_between(az,mn,mx,color='#bfd5e4',label='Six controls')
        lo.fill_between(az,mn-base,mx-base,color='#bfd5e4')
        lo.axhline(0,color=colors[0],lw=1.)
        if not pair:lo.axhline(-3,color='#95462e',lw=.9,linestyle='--')
        for k,style,color,name in zip(['D','H24','reduced','coupled'],lines,colors,texts):
            y=t[k+key].to_numpy()
            hi.plot(az,y,color=color,ls=style,lw=2.,label=name)
            hi.scatter(focus,y[i],color=color,s=18,zorder=5)
            if k!='D':
                lo.plot(az,y-base,color=color,ls=style,lw=2.)
                lo.scatter(focus,y[i]-base[i],color=color,s=18,zorder=5)
        hi.set_ylabel('Change (dB)' if pair else 'Level (dBsm)')
        lo.set_ylabel('Difference from D (dB)')
        lo.set_xlabel('Azimuth (degrees)')
        hi.set_title(f'{focus}°',loc='right',color='#8c421c')
    fig.suptitle('5 GHz     /     −60° elevation     /     First symmetry sector',fontsize=14)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside lower center',ncol=5,frameon=False)
    fig.savefig(dst/'focus.png',dpi=140)
    plt.close(fig)
