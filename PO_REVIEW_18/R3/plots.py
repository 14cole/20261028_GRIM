"""Keep both polarizations and all weak samples in every azimuth comparison."""
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np

PALETTE=['#1a7981','#be4d24','#284681','#965495','#a07d00','#96523e']

def angular(folder,z,system,stress):
    prefix='Hard cap equations' if system=='caps' else 'All surface equations in fit'
    fig,ax=plt.subplots(6,2,figsize=(13,14.5),sharex=True)
    names=(['no_factor_two','reverse_forcing','same_sector','hermitian','omit_fixed','relax_caps']
           if stress else ['plain','w0.1','w1','w10','half_sites'])
    labels=(['No factor 2','Reverse forcing','Same sector','Hermitian','No fixed field','Relax caps']
            if stress else ['Ordinary','Weight 0.1','Weight 1','Weight 10','Half sites'])
    if stress and system=='all':
        names=names[:4]
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            u,v=ax[2*i:2*i+2,j]
            a=z[(z.el_deg==el)&(z.pol==pol)&(z.system==system)]
            reference=a[a.test=='w1']
            u.plot(reference.az_deg,reference.ref_dBsm,color='#101b2d',lw=2.3,label='Direct QR, weight 1')
            u.set_title(f'{el:+d}°  {pol}',loc='left',fontsize=11)
            if stress:v.axhspan(-3,3,color='#d8efe6')
            v.axhline(0,color='#667b86',lw=.7)
            for k,name in enumerate(names):
                d=a[a.test==name]
                assert len(d)==72
                style=dict(lw=1.2,color=PALETTE[k],ls='--' if name=='w1' else '-',label=labels[k])
                u.plot(d.az_deg,d.level_dBsm,**style)
                v.plot(d.az_deg,d.delta_dB*(1 if stress else 1.e12),**style)
            for plot in (u,v):
                plot.grid(alpha=.17)
                plot.set_xlim(0,360)
                plot.set_xticks(np.arange(0,361,45))
                plot.spines[['right','top']].set_visible(False)
            u.set_ylabel('Level (dBsm)')
            v.set_ylabel('Difference (dB)' if stress else 'Difference (10⁻¹² dB)')
            if i==2:v.set_xlabel('Azimuth (degrees)')
    title=('Perturbations relative to unit-weight direct QR' if stress else 'Reduced minus matched direct QR')
    fig.suptitle('10 GHz  ·  '+prefix+'  ·  '+title,y=.992,fontsize=14)
    fig.legend(*ax[0,0].get_legend_handles_labels(),ncol=4 if stress else 6,fontsize=9,loc='upper center',
               bbox_to_anchor=(.5,.977),frameon=False)
    fig.tight_layout(rect=(0,0,1,.935 if stress else .95))
    fig.savefig(folder/(system+('_changes' if stress else '')+'.png'),dpi=123)
    plt.close(fig)

def draw(folder,table,s):
    for tag in ['all','caps']:
        for stress in [False,True]:
            angular(folder,table,tag,stress)
    fig,ax=plt.subplots(1,2,figsize=(12.5,5.3))
    for p,keys,title in zip(ax,[
            [('gram','Direct Gram'),('current','Reduced SVD'),('qr_svd','Tall SVD vs QR')],
            [('field','Exterior'),('held','Held sites'),('gradient','Stationarity'),('residual','Surface replay')]],
            ['Relative current discrepancy','Reduced SVD checks']):
        for i,(name,text) in enumerate(keys):
            p.loglog(s.plain,s[name],'.-',ms=8,lw=1.6,color=PALETTE[i],label=text)
        p.set_title(title,loc='left',fontsize=12)
        p.set_xlabel('Condition number of square matrix')
        p.set_ylabel('Relative norm')
        p.grid(alpha=.2)
        p.legend(frameon=False,fontsize=9)
        p.spines[['right','top']].set_visible(False)
    fig.suptitle('Controlled complex systems  ·  one increasingly weak direction',fontsize=14)
    fig.tight_layout(rect=(0,0,1,.94))
    fig.savefig(folder/'stress.png',dpi=137)
    plt.close(fig)
