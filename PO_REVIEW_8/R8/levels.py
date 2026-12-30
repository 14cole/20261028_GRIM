"""Change in level as the triangular region is refined with the round regions fixed."""
from model import *

def levels():
    data=[]
    for g in (5,6,7):
        with np.load(R2/f'fields_{g}_10_16_high.npz') as f:
            data.append(10*np.log10(4*np.pi*abs(f['amp'][-1])**2))
    z=np.stack(data)
    az,el,pol=np.meshgrid(np.arange(0,360,5),[-60,0,60],['VV','HH'],indexing='ij')
    dep=(z[1].max(0)-z[1]).ravel()
    d=pd.DataFrame(dict(GHz=10,az_deg=az.ravel(),el_deg=el.ravel(),pol=pol.ravel(),
                        ref_dBsm=z[1].ravel(),depth_dB=dep,depth_from_dB=10*(dep//10),
                        mesh_range_dB=np.ptp(z,axis=0).ravel()))
    for g in (5,7):
        d[f'g{g}_dBsm']=z[g-5].ravel()
        d[f'g{g}_dB']=z[g-5].ravel()-d.ref_dBsm
    return d

def chart(d):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(4,3,figsize=(13,8.6),sharex=True,
                  gridspec_kw=dict(height_ratios=[1.5,1.,1.5,1.]))
    for j,el in enumerate([-60,0,60]):
        for k,pol in enumerate(['VV','HH']):
            a,b=axes[2*k:2*k+2,j]
            s=d[(d.el_deg==el)&(d.pol==pol)]
            b.axhspan(-3,3,color='#e0f0ea')
            a.plot(s.az_deg,s.ref_dBsm,color='#182c46',lw=3,label='Band 6')
            for g,col,style in [(5,'#b25126','--'),(7,'#117764','-')]:
                a.plot(s.az_deg,s[f'g{g}_dBsm'],color=col,ls=style,lw=1.5,label=f'Band {g}')
                b.plot(s.az_deg,s[f'g{g}_dB'],color=col,ls=style,lw=1.35)
            if not j:
                a.set_ylabel(pol+'  dBsm')
                b.set_ylabel('Δ dB')
            if not k:a.set_title(f'10 GHz   /   {el}° elevation',fontsize=11)
            if k:b.set_xlabel('Azimuth (degrees)')
            for ax in (a,b):
                ax.set_xlim(0,360)
                ax.set_xticks(np.arange(0,361,60))
                ax.tick_params(labelsize=8)
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.2)
    fig.subplots_adjust(top=.91,left=.064,bottom=.068,right=.981,hspace=.26,wspace=.19)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=3,frameon=False)
    fig.savefig(HERE/'band.png',dpi=120)
    plt.close(fig)

if __name__=='__main__':
    d=levels()
    d.to_csv(HERE/'levels.csv',index=False)
    counts=d.assign(g5=d.g5_dB.abs()>3,g7=d.g7_dB.abs()>3,n=1)
    counts.groupby(['depth_from_dB','el_deg','pol'])[['n','g5','g7']].sum().to_csv(HERE/'depth.csv')
    print(counts.groupby('depth_from_dB')[['n','g5','g7']].sum().to_string())
    chart(d)
