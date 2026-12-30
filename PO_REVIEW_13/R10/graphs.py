"""Fixed-azimuth-cut plots of pair levels, the diagnostic and power balance."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
HERE=Path(__file__).resolve().parent
Q=['Q246','Q346','Q446','Q546']
COLORS=['#274463','#bf4e0a','#007969','#894b9a']
def axes(title):
    fig,ax=plt.subplots(4,3,figsize=(15,11),sharex=True)
    fig.suptitle('10 GHz   •   '+title,y=.995,fontsize=15)
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate([-60,0,60]):
            top,bottom=ax[i*2:i*2+2,j]
            top.set_title(f'{pol}    {el}° elevation')
            for a in [top,bottom]:
                a.spines[['top','right']].set_visible(False)
                a.set_xlim(-2,357)
                a.set_xticks([0,60,120,180,240,300,355])
                a.ticklabel_format(axis='y',useOffset=False)
                a.grid(alpha=.2)
                a.tick_params(labelsize=8)
            if i==1:bottom.set_xlabel('Azimuth (degrees)')
    return fig,ax

def plots(d,p):
    for key,title in [('pair','Order pair ±6'),('diagnostic','Order pair ±6 with the other Q346 orders held fixed'),('phase','Order pair ±6 phase error and change'),('power','Original power bias and radiated change')]:
        for rule in [Q[:2],Q[2:]]:
            fig,ax=axes(title)
            for i,pol in enumerate(['VV','HH']):
                for j,el in enumerate([-60,0,60]):
                    up,lo=ax[2*i:2*i+2,j]
                    if not j:
                        up.set_ylabel('Power bias (%)' if key=='power' else 'Phase error (degrees)' if key=='phase' else 'Level (dBsm)')
                        lo.set_ylabel('Power shift (%)' if key=='power' else 'Phase shift (degrees)' if key=='phase' else 'Difference from smooth (dB)')
                    src=p if key=='power' else d[d.field==('pair' if key=='phase' else key)]
                    q=src[(src.el_deg==el)&(src.pol==pol)]
                    if key not in ['power','phase']:
                        x=q[(q.rule==rule[0])&(q.method=='original')]
                        up.plot(x.az_deg,x.smooth_dBsm,label='Smooth',color='black',lw=1.2)
                        lo.axhline(0,color='black',lw=.7)
                    for h,r in enumerate(rule):
                        for k,m in enumerate(['original','G364']):
                            t=q[(q.rule==r)&(q.method==m)]
                            a=t.az_deg
                            style=dict(color=COLORS[2*h+k],lw=1.1,ls='--' if k else '-',marker=['o','s','^','D'][2*h+k],
                                markevery=(h*2+k+1,7),ms=3.5,label=f'{r} {m}')
                            if key=='phase':
                                up.plot(a,t.phase_deg,**style)
                                if k:lo.plot(a,t.shift_deg,**style)
                            elif key=='power':
                                style.update(color=COLORS[2*h],marker=['o','^'][h],label=r)
                                if k:
                                    lo.plot(a,t.radiated_shift_pct,**style)
                                else:
                                    style['label']=r
                                    up.plot(a,t.native_bias_pct,**style)
                            else:
                                up.plot(a,t.dBsm,**style)
                                lo.plot(a,t.error_dB,**style)
            fig.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,.97),ncol=5,frameon=False)
            fig.subplots_adjust(left=.078,right=.99,bottom=.055,top=.90,wspace=.29,hspace=.45)
            fig.savefig(HERE/f'{key}_{rule[0]}.png',dpi=125)
            plt.close(fig)
