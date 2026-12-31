"""Every signed change over azimuth on the three VV and HH cuts."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def draw(here,d,bases,stages):
    style=[dict(color='#285999',lw=1.55),dict(color='#ca5d12',lw=1.35,ls='--'),
           dict(color='#953583',lw=1.2,ls=':'),dict(color='#936922',lw=1.3,ls=(0,(5,2,1,2))),
           dict(color='#00756a',lw=1.25,ls='-.')]
    labels=['Base','Higher','Higher + self','Base + self and edges','Higher + self and edges']
    controls=[k+'_dBsm' for k in ['F641','F756','F871','A905','H871','S24','C40','T3']]
    for basis in bases:
        fig,ax=plt.subplots(9,2,sharex=True,figsize=(14,18),height_ratios=[1.23,1,1]*3,
                            gridspec_kw=dict(hspace=.38,wspace=.22,left=.08,right=.98,bottom=.042,top=.922))
        fig.suptitle(f'A · 10 GHz · {basis}12 on a single surface with five integration rules',y=.986,size=16)
        for i,el in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                top,mid,low=ax[3*i:3*i+3,j]
                top.set_title(f'{el:+d}°   {pol}',loc='left',pad=4,size=11)
                for a,name in zip([top,mid,low],['Level (dBsm)','vs. F871 (dB)','vs. base (dB)']):
                    a.spines[['top','right']].set_visible(False)
                    a.set_ylabel(name)
                    a.grid(alpha=.16)
                    a.set_xticks(np.arange(0,361,45))
                    a.set_xlim(0,360)
                    a.tick_params(labelsize=9)
                if i==2:low.set_xlabel('Azimuth (degrees)')
                t=d[(d.basis==basis)&(d.el_deg==el)&(d.pol==pol)]
                b=t[t.stage=='base']
                top.plot(b.az_deg,b.ref_dBsm,color='#162332',lw=1.75,label='F871')
                top.fill_between(b.az_deg,b[controls].min(axis=1),b[controls].max(axis=1),
                                 color='#b6c1cd',alpha=.58,label='Eight controls')
                mid.axhspan(-3,3,color='#def0ec',zorder=-5)
                for a in [mid,low]:a.axhline(0.,lw=.75,color='#61778e')
                for stage,label,s in zip(stages,labels,style):
                    q=t[t.stage==stage]
                    assert len(q)==72
                    top.plot(q.az_deg,q.level_dBsm,label=label,**s)
                    mid.plot(q.az_deg,q.F871_dB,**s)
                    if stage!='base':low.plot(q.az_deg,q.delta_dB,**s)
        fig.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',ncol=7,
                   bbox_to_anchor=(.5,.967),frameon=False,fontsize=9.3,columnspacing=1.2)
        fig.savefig(here/(basis+'.png'),dpi=128)
        plt.close(fig)
