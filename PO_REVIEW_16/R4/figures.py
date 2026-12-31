"""Signed side-by-side changes and azimuth-resolved tests of agreement."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np
HERE=Path(__file__).resolve().parent

def plot(z,tag,tracking=False):
    if tracking:
        for h in ('taper','cylinder'):
            draw(z[z.endpoint==h],tag+'_'+h,'Taper → half slope' if h=='taper' else 'Cylinder → half slope',True)
    else:
        draw(z,tag,'Half slope',False)

def draw(z,tag,title,tracking):
    fig,axes=plt.subplots(4,3,figsize=(16,10),layout='constrained',sharex=True)
    labels={'po':'PO','option':'GHOST option'}
    ycol='_shift_dB' if tracking else '_change_dB'
    selected='matched' if tracking else 'eligible'
    for i,p in enumerate(['VV','HH']):
        for j,e in enumerate([-60,0,60]):
            v=z[(z.pol==p)&(z.el_deg==e)]
            top,low=axes[2*i:2*i+2,j]
            assert len(v)==72
            top.set_title(f'10 GHz    {title}    {p}    {e:g}° elevation')
            cols=['F871','S24']+([] if tracking else ['fit16','fit24'])
            top.fill_between(v.az_deg,v[[k+ycol for k in cols]].min(axis=1),v[[k+ycol for k in cols]].max(axis=1),
                             color='#bdcddd',alpha=.72,label='Reference range')
            for k,col,ls in zip(['F871','S24','po','option'],['#182f46','#6687b9','#007368','#bc4716'],['-',':','--','-.']):
                top.plot(v.az_deg,v[k+ycol],color=col,label=labels.get(k,k),lw=1.45,ls=ls)
                if k in ('po','option'):
                    low.plot(v.az_deg,v[k+'_error_dB'],color=col,lw=1.3,ls=ls)
                    s=v[v[selected]]
                    low.scatter(s.az_deg,s[k+'_error_dB'],color=col,s=9)
            low.axhspan(-3,3,color='#ecf5eb')
            if j==0:
                top.set_ylabel('Shift in B minus A (dB)' if tracking else 'B minus A (dB)')
                low.set_ylabel('Error vs F871 (dB)')
            for y in (top,low):
                y.axhline(0,lw=.6,c='gray');y.grid(alpha=.2)
                y.spines[['top','right']].set_visible(False)
                y.set_xticks(range(0,361,60));y.set_xlim(-2,360)
            if i:low.set_xlabel('Azimuth (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/f'{tag}.png',dpi=145)
    plt.close(fig)

def rule_map(z):
    colors=['#d6dbe2','#ffffff','#087463','#ffc96b','#bd3152']
    labels=['Ineligible','Declined','Correct and both sizes within 3 dB','Correct with a size miss','Wrong direction']
    rules=[('same_direction','Same sign'),('large','Plus size floor'),('close_change','Also close in change'),
           ('close_levels','Also close in levels'),('six_signs','Same sign and size floor across slopes')]
    fig,axes=plt.subplots(4,1,figsize=(17,9),layout='constrained',sharex=True)
    for ax,(pol,e) in zip(axes,[('VV',-60),('VV',60),('HH',-60),('HH',60)]):
        d=z[(z.pol==pol)&(z.el_deg==e)]
        np.testing.assert_array_equal(d.az_deg,np.arange(0,360,5))
        failed=(d.po_error_dB.abs()>3)|(d.option_error_dB.abs()>3)
        grid=[]
        for key,_ in rules:
            grid.append(np.select([~d.eligible,~d[key],~d.po_right,failed],[0,1,4,3],default=2))
        ax.imshow(grid,aspect='auto',cmap=ListedColormap(colors),interpolation='none',vmin=0,vmax=4)
        ax.set_xticks(np.arange(0,72,3),d.az_deg.to_numpy()[::3].astype(int))
        ax.set_yticks(range(len(rules)),[name for _,name in rules])
        ax.set_xticks(np.arange(.5,71.5),minor=True)
        ax.set_yticks(np.arange(.5,len(rules)-.5),minor=True)
        ax.grid(which='minor',lw=.5,color='#8995a1')
        ax.tick_params(which='both',length=0,pad=5,labelsize=10)
        ax.set_title(f'10 GHz    Half slope    {pol}    {e:+d}° elevation',loc='left',weight='bold',fontsize=12)
    axes[-1].set_xlabel('Azimuth (degrees)')
    fig.legend(handles=[Patch(facecolor=x,edgecolor='#8995a1',linewidth=.6,label=y)
                        for x,y in zip(colors,labels)],loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/'decisions.png',dpi=145)
    plt.close(fig)

def swap_plot(swaps):
    labels=['F871','Tab result','Replace mean only','Replace difference only']
    colors=['#182f46','#bc4716','#007368','#834fb4']
    series=['ref','tab','replace_mean','replace_difference']
    for k,name in [('po','PO'),('option','GHOST option')]:
        q=swaps[(swaps.method==k)&(swaps.control=='F871')]
        fig,axes=plt.subplots(8,3,figsize=(17,15),layout='constrained',sharex=True)
        for i,pol in enumerate(['VV','HH']):
            for j,e in enumerate([-60,0,60]):
                v=q[(q.pol==pol)&(q.el_deg==e)]
                assert len(v)==72
                col=axes[i*4:i*4+4,j]
                col[0].set_title(f'10 GHz    {name}    {pol}    {e:g}° elevation')
                for key,color,label,ls in zip(series,colors,labels,['-','--',':','-.']):
                    for ax,end in zip(col,['_A_dBsm','_B_dBsm','_change_dB','_change_error_dB']):
                        if key=='ref' and end=='_change_error_dB':continue
                        ax.plot(v.az_deg,v[key+end],label=label,color=color,lw=1.5,ls=ls)
                col[3].axhspan(-3,3,color='#ecf5eb')
                for ax,title in zip(col,['A (dBsm)','B (dBsm)','B minus A (dB)','Change error (dB)']):
                    ax.grid(alpha=.23)
                    if j==0:ax.set_ylabel(title)
                    ax.set_xticks(range(0,361,60));ax.set_xlim(-2,360)
                    ax.spines[['top','right']].set_visible(False)
                for ax in col[2:]:ax.axhline(0,lw=.7,color='gray')
                if i:col[-1].set_xlabel('Azimuth (degrees)')
        fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
        fig.savefig(HERE/f'interference_{k}.png',dpi=115)
        plt.close(fig)
