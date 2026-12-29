from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def draw(az,freq,levels,exact):
    here=Path(__file__).resolve().parent
    err = levels-exact[None,:,None]
    np.savez_compressed(here/'all_looks.npz',GHz=freq,az_deg=az,el_deg=0,pol=['VV','HH'],
                        PO_dBsm=levels,Mie_dBsm=exact,delta_dB=err,below_peak_dB=exact.max()-exact)
    fig,axs=plt.subplots(2,2,figsize=(12,6),gridspec_kw={'width_ratios':[1.7,1]})
    fig.subplots_adjust(left=.086,right=.96,top=.8,bottom=.12,hspace=.25,wspace=.17)
    fig.text(.086,.93,'Zero-ohm regression    /    25 mm sphere',fontsize=17,weight='bold',color='#192c42')
    fig.text(.086,.873,'One sweep of 1,001 entries at 0° elevation    •    VV and HH overlap    •    Shading marks ±3 dB')
    k=abs(err).max(axis=(0,2)).argmax()
    for j,(x,y,r,label) in enumerate([(freq,levels[2],exact,'Frequency (GHz)   •   azimuth 30°'),
                                     (az,levels[:,k],np.full_like(az,exact[k]),f'Azimuth (degrees)   •   {freq[k]:.3f} GHz')]):
        a,b=axs[:,j]
        a.plot(x,r,color='#182f57',label='Mie')
        a.plot(x,y[:,0],color='#b1491a',label='PO VV',lw=1.8)
        a.plot(x,y[:,1],color='#b1491a',ls='--',label='PO HH')
        b.axhspan(-3,3,color='#e2f1ea')
        b.plot(x,y-r[:,None],color='#b1491a',lw=1.5)
        b.set_xlabel(label)
        for ax in [a,b]:
            ax.set_xlim(x.min(),x.max())
            ax.grid(alpha=.2)
    axs[0,0].set_ylabel('Level (dBsm)')
    axs[1,0].set_ylabel('PO − Mie (dB)')
    fig.legend(*axs[0,0].get_legend_handles_labels(),ncol=3,loc='upper right',bbox_to_anchor=(.96,.97),frameon=False)
    fig.savefig(here/'batch.png',dpi=125)
    plt.close(fig)
