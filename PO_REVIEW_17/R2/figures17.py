"""Plots in physical coordinates of the first fin on each half-taper drawing."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import Normalize
HERE=Path(__file__).resolve().parent

def face(detail):
    fig,axes=plt.subplots(2,2,figsize=(12,7.5),sharex=True,sharey=True)
    fig.subplots_adjust(left=.08,right=.87,bottom=.095,top=.855,hspace=.22,wspace=.08)
    fig.suptitle('Shared-edge integration on the broad faces',fontsize=16,y=.983)
    fig.text(.5,.913,'First fin   ·   10 GHz   ·   largest higher-rule discrepancy per triangle, in parts per million',
             ha='center',fontsize=11)
    for row,case in enumerate('AB'):
        with np.load(HERE/case/'mesh.npz') as z:t=z['t']
        q=detail[(detail.case==case)&(detail.kind=='edge')]
        gap=np.zeros(len(t))
        for i in [q.i,q.j]:
            np.maximum.at(gap,i.to_numpy(),q.higher_rel.to_numpy()*1.e6)
        ids=(np.arange(len(t))-4176)//4
        for col,side in enumerate(['lower azimuth','higher azimuth']):
            ax=axes[row,col]
            choose=(ids>=0)&(ids<504)&(ids%42<36)&(ids%2==col)
            assert choose.sum()==864
            xyz=t[choose]
            vertices=np.stack([xyz[:,:,2],np.linalg.norm(xyz[:,:,:2],axis=2)],axis=-1)*1000
            artist=PolyCollection(vertices,array=gap[choose],cmap='magma',norm=Normalize(0,145),
                                  edgecolors='face',linewidths=.24)
            ax.add_collection(artist)
            ax.set_title(f'{case}   ·   {side} side',loc='left',fontsize=11)
            ax.set_aspect('equal')
            ax.set_xlim(2,210)
            ax.set_ylim(77,199)
            ax.set_yticks(np.arange(80,200,20))
            ax.spines[['top','right']].set_visible(False)
            if row:ax.set_xlabel('Axial station from base (mm)')
            if not col:ax.set_ylabel('Radius from axis (mm)')
    cbar=fig.colorbar(artist,cax=fig.add_axes([.89,.17,.018,.61]))
    cbar.set_label('Relative block discrepancy (ppm)')
    fig.savefig(HERE/'faces.png',dpi=160)
    plt.close(fig)

def cyclic(roots,shifts):
    fig,axes=plt.subplots(2,3,figsize=(13,7.9),width_ratios=[1.55,1,1])
    fig.subplots_adjust(left=.075,right=.979,top=.815,bottom=.095,hspace=.37,wspace=.32)
    fig.suptitle('The same junctions with different starting corners',fontsize=16,y=.988)
    fig.text(.5,.93,'10 GHz   ·   higher-rule discrepancy from direct integration, in parts per million',
             ha='center',fontsize=11)
    for row,case in enumerate('AB'):
        ax=axes[row,0]
        for col,(key,name,color) in enumerate([('minus','Lower azimuth','#215596'),('plus','Higher azimuth','#b64d16')]):
            x=shifts[(shifts.case==case)&(shifts.section==key)]
            y=x[x.wall_shift==0]
            for n,ls,label in [(0,'-','original'),(1,'--','fin shifted')]:
                v=y[y.fin_shift==n].groupby('position').median(numeric_only=True)
                assert len(v)==18
                ax.plot(v.z_mm,v.higher_rel*1.e6,color=color,lw=1.65,ls=ls,label=name+', '+label)
            other=axes[row,col+1]
            tab=x.groupby(['wall_shift','fin_shift']).higher_rel.median().unstack().to_numpy()*1.e6
            other.imshow(tab,cmap='Blues',norm=Normalize(0,100))
            for i in range(3):
                for j in range(3):
                    value=tab[i,j]
                    other.text(j,i,f'{value:.1f}',ha='center',va='center',color='white' if value>55 else '#14304c')
            other.set_xticks(range(3));other.set_yticks(range(3))
            other.set_xlabel('Fin shift')
            other.set_ylabel('Wall shift')
            other.set_title(f'{case}   ·   {name} median',fontsize=11)
        ax.grid(alpha=.2)
        ax.spines[['top','right']].set_visible(False)
        ax.set_ylim(0,143)
        ax.set_xlim(49,205)
        ax.set_xticks([50,75,100,125,150,175,200])
        ax.set_title(f'{case}   ·   Long sides of the junction',fontsize=11)
        ax.set_ylabel('Discrepancy (ppm)')
        ax.set_xlabel('Axial station from base (mm)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),ncol=4,frameon=False,loc='upper center',bbox_to_anchor=(.5,.914))
    fig.savefig(HERE/'cyclic.png',dpi=153)
    plt.close(fig)

def draw(detail,roots,shifts):
    face(detail)
    cyclic(roots,shifts)
