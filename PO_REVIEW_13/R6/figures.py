"""Azimuth sweeps of the tab, rotation identities and control differences."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
HERE=Path(__file__).resolve().parent
INK='#132e48';TEAL='#086d68';ORANGE='#ad4819';VIOLET='#73559d'

def plot(t,v):
    for mode in ['quarter','bounce','rotated','physical']:
        fig,ax=plt.subplots(4,3,figsize=(14,10),layout='constrained',sharex=True,
                            gridspec_kw={'height_ratios':[1.3,1,1.3,1]})
        for j,f in enumerate([3,5,10]):
            for i,pol in enumerate(['VV','HH']):
                a,b=ax[2*i:2*i+2,j]
                for u in [a,b]:
                    u.set_xlim(-2,360);u.set_xticks(np.arange(0,361,60))
                    u.grid(alpha=.2)
                    u.tick_params(labelsize=8)
                if mode=='physical':
                    q=v[(v['case']=='B')&(v.GHz==f)&(v.el_deg==60)&(v.pol==pol)]
                    x=q.az_deg.to_numpy()
                    a.plot(x,q.ref_dBsm,color=INK,lw=1.6,label='Whole calculation')
                    for tag,lab,color,ls in [('before','Tab PO',ORANGE,'-'),('after','Squared metric',TEAL,'--')]:
                        a.plot(x,q[tag+'_dBsm'],lw=1.2,color=color,ls=ls,label=lab)
                        b.plot(x,q[tag+'_dB'],lw=1.2,color=color,ls=ls)
                    b.axhspan(-3,3,color='#eff6f8')
                    title='B    total';ylabel='Difference (dB)'
                else:
                    field='bounce' if mode=='bounce' else 'amp'
                    d=t[(t.field==field)&(t.GHz==f)&(t.el_deg==60)&(t.pol==pol)]
                    rotated=mode=='rotated'
                    if rotated:
                        names=['covariance_rotated','covariance_rotated_trial']
                        title='A    co-rotation by 7°';ylabel='Change on rotation (dB)'
                    else:
                        names=['native','B_trial']
                        title='B    '+('multiple reflections' if mode=='bounce' else 'total')
                        ylabel='Quarter-turn change (dB)'
                    for k,(tag,lab,col) in enumerate(zip(names,['Tab method','Squared metric'],[ORANGE,TEAL])):
                        q=d[d.test==tag]
                        x=q.az_deg.to_numpy()
                        first,second=q.first_dBsm,q.second_dBsm
                        if k==0:a.plot(x,first,c=INK,lw=1.5,label='Starting level')
                        a.plot(x,second,c=col,ls=['-','--'][k],lw=1.25,label=lab+' after turn')
                        b.plot(x,q.signed_dB,c=col,ls=['-','--'][k],lw=1.3)
                    if mode=='bounce':b.axhspan(-3,3,color='#eff6f8')
                a.set_title(f'{title}    {f} GHz    +60° {pol}',fontsize=10)
                if j==0:
                    a.set_ylabel('Level (dBsm)')
                    b.set_ylabel(ylabel)
                if i==1:b.set_xlabel('Azimuth after turn (degrees)' if mode=='rotated' else 'Azimuth (degrees)')
        fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
        fig.savefig(HERE/(mode+'.png'),dpi=140)
        plt.close(fig)
