from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def render(az,freq,fields,truth,diff,delta,db):
    for h,pol in enumerate(['VV','HH']):
        fig,axes=plt.subplots(2,4,figsize=(15.5,7.4))
        fig.subplots_adjust(left=.071,right=.956,bottom=.105,top=.81,hspace=.55,wspace=.34)
        fig.text(.071,.933,f'25 mm conducting sphere   /   {pol}',fontsize=18,weight='bold',color='#192c42')
        fig.text(.071,.87,'Each cell is one sample. Both rows use the same scale in each column. Differences are test minus Mie.')
        limits=[(-33,-21),(-8,8)]
        for vals in [diff.real,diff.imag]:
            vmax=np.ceil(np.max(abs(vals))*1000)
            limits.append((-vmax,vmax))
        levels=db(fields)
        limits[0]=(np.floor(min(levels.min(),db(truth).min())),np.ceil(max(levels.max(),db(truth).max())))
        for i,name in enumerate(['PO','GHOST option']):
            for j,(matrix,title) in enumerate([(levels,'Level (dBsm)'),(delta,'Signed error (dB)'),
                                               (diff.real*1000,'Real difference (mm)'),
                                               (diff.imag*1000,'Imaginary difference (mm)')]):
                ax=axes[i,j]
                im=ax.pcolormesh(az,freq,matrix[i,:,:,h].T,shading='nearest',cmap='RdBu_r' if j else 'viridis',
                                 vmin=limits[j][0],vmax=limits[j][1])
                ax.set_xticks([0,90,180,270,355])
                ax.set_yticks([1,3,5,7,10])
                if not j:
                    ax.set_ylabel(name+'\nFrequency (GHz)',weight='bold')
                ax.set_title(title,fontsize=11)
                fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.07,pad=.17,aspect=23)
        fig.supxlabel('Azimuth (degrees)',fontsize=11,y=.02)
        fig.savefig(Path(__file__).with_name('residual_'+pol+'.png'),dpi=120)
        plt.close(fig)
    fig,axes=plt.subplots(2,3,figsize=(12,6),sharex=True)
    fig.subplots_adjust(top=.8,left=.085,right=.96,hspace=.18,bottom=.12)
    fig.text(.085,.922,'25 mm conducting sphere   /   0° elevation',weight='bold',fontsize=17,color='#192c42')
    fig.text(.085,.86,'Solid lines show VV. Dashed lines show HH. Shading marks ±3 dB.')
    for j,f in enumerate([1,3.5,10]):
        k=list(freq).index(f)
        axes[0,j].set_title(f'{f} GHz')
        axes[1,j].axhspan(-3,3,color='#e2f1ea')
        for i,(color,name) in enumerate([('#ad4516','PO'),('#046c7a','GHOST option')]):
            for h,style in enumerate(['-','--']):
                axes[0,j].plot(az,db(fields[i,:,k,h]),style,color=color,label=name if h==0 else None)
                axes[1,j].plot(az,delta[i,:,k,h],style,color=color)
        axes[0,j].axhline(db(truth[k]),color='#1c2942',ls=':',label='Mie')
        for ax in axes[:,j]:
            ax.grid(alpha=.22)
            ax.set_xlim(0,355)
            ax.set_xticks([0,90,180,270,355])
    axes[0,0].set_ylabel('Level (dBsm)')
    axes[1,0].set_ylabel('Test − Mie (dB)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper right',bbox_to_anchor=(.965,.972),ncol=3,frameon=False)
    fig.supxlabel('Azimuth (degrees)',fontsize=11,y=.02)
    fig.savefig(Path(__file__).with_name('levels.png'),dpi=120)
    plt.close(fig)
