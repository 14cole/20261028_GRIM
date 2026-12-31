"""Full azimuth levels and change errors. Keep every weak or unqualified look."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from levels19 import *

COLORS={'plain':'#bb5226','W1':'#007470','strong':'#6442a4'}
STYLE={'plain':'--','W1':'-','strong':'-.'}
TITLES={'plain':'Ordinary trial','W1':'Weight 1','strong':'Weight 10'}
DESIGN={'S':'span +2.117 mm','O':'tangential offset +1.058 mm','K':'forward tip +2.117 mm'}

def cuts(folder,x):
    for (c,w,k),z in x.groupby(PAIRKEY+['method'],sort=False):
        fig,axs=plt.subplots(8,3,figsize=(17,16),sharex=True,height_ratios=[1,1,1.18,1.18]*2)
        window='individual levels' if w==0 else f'{w}° mean power'
        fig.suptitle(f'Drawing {c} minus D   ·   {DESIGN[c]}   ·   {k}   ·   5 GHz   ·   {window}',
                     fontsize=17,y=.993)
        for i,pol in enumerate(['VV','HH']):
            for j,el in enumerate([-60,0,60]):
                g=z[(z.pol==pol)&(z.el_deg==el)]
                p=g[g.variant=='plain']
                a,b,d,e=axs[4*i:4*i+4,j]
                az=p.az_deg.to_numpy()
                equal(az,np.arange(0,360,5))
                a.set_title(f'{el:+d}°   {pol}',loc='left',fontsize=12)
                for ax,r in [(a,'D'),(b,'X')]:
                    vals=p[[key+'_'+r+'_dBsm' for key in REF]].to_numpy()
                    ax.fill_between(az,vals.min(1),vals.max(1),facecolor='#b1c4d3',alpha=.64)
                    ax.plot(az,p['b_'+r+'_dBsm'],lw=1.9,color='#152a39',label='Fine ordinary')
                    ax.plot(az,p['fit_b_'+r+'_dBsm'],lw=1.25,ls=':',color='#647683',label='Fine W1 control')
                d.fill_between(az,p.ref_min_dB,p.ref_max_dB,facecolor='#b1c4d3',alpha=.64,label='Control range')
                d.axhline(0,lw=.75,color='#768493')
                d.plot(az,p.b_change_dB,lw=1.85,color='#152a39',label='Fine ordinary')
                d.plot(az,p.fit_b_change_dB,lw=1.25,ls=':',color='#647683',label='Fine W1 control')
                e.axhspan(-3.,3.,color='#dfefe7',label='±3 dB')
                e.axhline(0,lw=.75,color='#768493')
                for v in FITS:
                    t=g[g.variant==v]
                    equal(t.az_deg,az)
                    for ax,key in [(a,'D_dBsm'),(b,'X_dBsm'),(d,'change_dB'),(e,'ordinary_error_dB')]:
                        ax.plot(az,t[key],color=COLORS[v],ls=STYLE[v],lw=1.15,label=TITLES[v])
                for ax,label in zip([a,b,d,e],['D (dBsm)',c+' (dBsm)',c+' − D (dB)','Change error (dB)']):
                    if j==0:ax.set_ylabel(label,fontsize=10)
                    ax.grid(alpha=.16)
                    ax.spines[['right','top']].set_visible(False)
                    ax.set_xticks(np.arange(0,361,45))
                    ax.set_xlim(0,360)
                if i==1:e.set_xlabel('Azimuth (degrees)')
        hs,ls=axs[2,0].get_legend_handles_labels()
        axh,axl=axs[3,0].get_legend_handles_labels()
        fig.legend(hs+[axh[0]],ls+[axl[0]],loc='upper center',frameon=False,
                   ncol=7,bbox_to_anchor=(.5,.975),fontsize=10)
        fig.tight_layout(rect=(0,0,1,.958),h_pad=.55,w_pad=.8)
        fig.savefig(folder/f'{c}_{k}_{w}.png',dpi=125)
        plt.close(fig)
