"""Draw both co-polar levels and signed changes across the full 360 degree cuts."""
from geometry import *
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
from axes import WALL_FS

def chart(data,title,names,output,threshold=3):
    freqs=sorted(data.GHz.unique())
    fig,axs=plt.subplots(4,len(freqs),figsize=(5*len(freqs),9.4),sharex=True,
        layout='constrained',gridspec_kw={'height_ratios':[1.45,1.,1.45,1.]},squeeze=False)
    for i,pol in enumerate(('VV','HH')):
        for j,f in enumerate(freqs):
            hi,lo=axs[2*i:2*i+2,j]
            q=data[(data.pol==pol)&(data.GHz==f)].sort_values('az_deg')
            if i==0:hi.set_title(f'{title}   /   {f} GHz',fontsize=11)
            hi.plot(q.az_deg,q.ref_dBsm,color='#142f48',lw=2.8,label=names['ref'])
            bad=q[~q.screened]
            lo.axhspan(-threshold,threshold,color='#e0efea')
            lo.axhline(0,lw=.8,color='#536c72')
            for (k,name),color,ls in zip(list(names.items())[1:],['#b9502d','#0c8065','#7643a5','#cc8b1c'],
                                        ['--','-',':','-.']):
                hi.plot(q.az_deg,q[k+'_dBsm'],color=color,ls=ls,lw=1.6,label=name)
                lo.plot(q.az_deg,q[k+'_dB'],color=color,ls=ls,lw=1.4)
            if len(data[~data.screened]):
                hi.scatter(bad.az_deg,bad.ref_dBsm,color='#11263a',marker='x',s=16,lw=1,label='Spread > 0.5 dB')
            if not j:
                hi.set_ylabel(pol+'   dBsm')
                lo.set_ylabel('Difference   (dB)')
            if i:lo.set_xlabel('Azimuth   (degrees)')
            for ax in (hi,lo):
                ax.grid(alpha=.22)
                ax.set_xlim(0,360)
                ax.set_xticks(np.arange(0,361,60))
                ax.spines[['top','right']].set_visible(False)
                ax.yaxis.set_major_formatter(ScalarFormatter(useOffset=False))
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=6,frameon=False)
    fig.savefig(HERE/(output+'.png'),dpi=115)
    plt.close(fig)
if __name__=='__main__':
    import sys
    for key in sys.argv[1:] or ['sphere','ibc','polygon','cylinder','union','pairs']:
        d=pd.read_csv(HERE/(('union' if key=='pairs' else key)+'_levels.csv'))
        for name,q in d.groupby('case'):
            if key=='sphere':
                chart(q,name+' sphere',dict(ref='Layer series',scalar='Planar impedance',
                    panels16='BoR 16',panels32='BoR 32'),'layers_'+name)
            elif key=='ibc':
                chart(q,name+' sphere',dict(ref='Scalar series',ghost='BoR 40'),'ibc_'+name,.1)
            elif key=='polygon':
                chart(q,'Wall '+name,dict(ref='Whole polygon',matched='Same rim',split='Split sides',
                    shift='Turned disk',mixed='Unequal rims'),'mesh_'+name)
                chart(q,'Wall '+name,dict(ref='Whole polygon',mixed='Unequal rims',fine='Finer rims',
                    remove='No seams',rings='Round seams'),'trial_'+name)
            elif key=='union':
                chart(q,'Wall '+name,dict(ref='Exact union mesh',mixed='Separate pieces',
                    flip='Reversed diagonals',rings='Round seams'),'union_'+name)
            elif key=='cylinder':
                chart(q,'Wall '+name,dict(ref='BoR 16 per λ',coarse='BoR 10 per λ',whole='Whole polygon',
                    mixed='Unequal rims',rings='Round seams'),'full_'+name)
                chart(q,'Wall '+name,dict(ref='BoR 16 per λ',mixed='Unequal rims',union='Exact union mesh',
                    remove='No seams',fine='Finer rims'),'other_'+name)
            elif key=='pairs':
                chart(q,'Wall '+name,dict(ref='Exact union mesh',mixed='Unequal rims',pairs='Labels only'),'pairs_'+name)
