"""Show signed A-to-B changes and errors for all angles and polarizations."""
from pathlib import Path
import matplotlib.pyplot as plt

def plot(z,methods,tag,aft=False):
    fig,axes=plt.subplots(4,3,figsize=(15,10),layout='constrained',sharex=True)
    labels={'po':'PO','option':'GHOST option'}
    for i,p in enumerate(['VV','HH']):
        for j,e in enumerate([-60,0,60]):
            v=z[(z.pol==p)&(z.el_deg==e)]
            top,low=axes[2*i:2*i+2,j]
            label='Aft change' if aft else 'Cylindrical aft'
            top.set_title(f'10 GHz    {label}    {p}    {e:g}° elevation')
            for k,col,ls in zip(['F871','S24']+methods,['#182f46','#6687b9','#007368','#bc4716'],['-',':','--','-.']):
                top.plot(v.az_deg,v[k+'_change_dB'],color=col,label=labels.get(k,k),lw=1.45,ls=ls)
                if k in methods:
                    low.plot(v.az_deg,v[k+'_error_dB'],color=col,lw=1.3,ls=ls)
                    s=v[v.eligible]
                    low.scatter(s.az_deg,s[k+'_error_dB'],color=col,s=9)
            low.axhspan(-3,3,color='#ecf5eb')
            if j==0:
                top.set_ylabel('Shift in B minus A (dB)' if aft else 'B minus A (dB)')
                low.set_ylabel('Error vs F871 (dB)')
            for y in (top,low):
                y.axhline(0,lw=.6,c='gray');y.grid(alpha=.2)
                y.set_xticks(range(0,361,60));y.set_xlim(-2,360)
            if i:low.set_xlabel('Azimuth (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(Path(__file__).resolve().parent/f'change_{tag}.png',dpi=145)
    plt.close(fig)

def decision_map(data):
    """Only one quarter-turn is distinct for the two coupled and control runs."""
    import numpy as np
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch
    colors=['#d6dbe2','#ffffff','#087463','#ffc96b','#bd3152']
    labels=['Ineligible','Declined','Correct and both sizes within 3 dB',
            'Correct with a size miss','Wrong direction']
    hulls=[('ogive_taper','Ogive, tapered aft'),('cone_taper','Cone, tapered aft'),
           ('ogive_cylinder','Ogive, cylindrical aft')]
    rules=[('agree','Same sign'),('large','Plus size floor'),('close_large','Also close in change'),
           ('levels_large','Also close in levels')]
    fig,axes=plt.subplots(4,3,figsize=(15,7.5),layout='constrained',sharex=True,sharey=True)
    for i,(pol,e) in enumerate([('VV',-60),('VV',60),('HH',-60),('HH',60)]):
        for j,(hull,name) in enumerate(hulls):
            ax=axes[i,j]
            d=data[(data.hull==hull)&(data.pol==pol)&(data.el_deg==e)&(data.az_deg<90)]
            np.testing.assert_array_equal(d.az_deg,np.arange(0,90,5))
            failed=(d.T_error_dB.abs()>3)|(d.F_error_dB.abs()>3)
            grid=[]
            for key,_ in rules:
                grid.append(np.select([~d.eligible,~d[key],~d.T_right,failed],[0,1,4,3],default=2))
            ax.imshow(grid,aspect='auto',cmap=ListedColormap(colors),interpolation='none',vmin=0,vmax=4)
            ax.set_xticks(range(18),d.az_deg.astype(int))
            ax.set_yticks(range(len(rules)),[name for _,name in rules])
            ax.set_xticks(np.arange(0.5,17.5),minor=True)
            ax.set_yticks(np.arange(0.5,len(rules)-0.5),minor=True)
            ax.grid(which='minor',lw=.6,color='#8995a1')
            ax.tick_params(which='both',length=0,pad=4,labelsize=9)
            if j==0:ax.set_ylabel(f'{pol}    {e:+d}°',weight='bold',labelpad=8)
            if i==0:ax.set_title(name,fontsize=13,pad=8)
            if i==3:ax.set_xlabel('Azimuth (degrees)')
    fig.legend(handles=[Patch(facecolor=x,edgecolor='#8995a1',linewidth=.6,label=y)
                        for x,y in zip(colors,labels)],loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(Path(__file__).resolve().parent/'decisions.png',dpi=145)
    plt.close(fig)
