from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def draw(rows):
    fig, axes=plt.subplots(4,4,figsize=(15,11),sharex=True)
    fig.subplots_adjust(left=.08,right=.97,top=.86,bottom=.08,hspace=.32,wspace=.32)
    fig.text(.08,.94,'Can a stable answer still miss by more than 3 dB?',fontsize=18,color='#192c42',weight='bold')
    fig.text(.08,.90,'Solid lines show PO levels    /    Dotted lines show Mie    /    Shading marks ±3 dB    /    VV and HH overlap')
    for i,mm in enumerate([6,17,43,74]):
        for j,el in enumerate([0,21]):
            a,b=axes[i,2*j:2*j+2]
            if not i:
                a.set_title(f'Level (dBsm)   •   {el}° elevation')
                b.set_title(f'PO − Mie (dB)   •   {el}° elevation')
            if not j:
                a.set_ylabel(f'{mm} mm radius',weight='bold')
            b.axhspan(-3,3,color='#e2f1ea')
            for f,c in zip([1.5,3.5,5.5,9.5],['#182f57','#b04a19','#0c796a','#9b4487']):
                for p in ['VV','HH']:
                    rr=sorted([r for r in rows if r['radius_mm']==mm and r['GHz']==f and
                               r['el_deg']==el and r['pol']==p],key=lambda r:r['az_deg'])
                    xs=[r["az_deg"] for r in rr]
                    a.axhline(rr[0]['Mie_dBsm'],ls=':',color=c)
                    a.plot(xs,[r['PO_dBsm'] for r in rr],color=c,label=f'{f} GHz' if p=='VV' else None)
                    b.plot(xs,[r['delta_dB'] for r in rr],color=c)
            for ax in (a,b):
                ax.grid(alpha=.16)
                ax.set_xticks([0,90,180,270,345])
                ax.set_xlim(0,345)
    fig.legend(*axes[0,0].get_legend_handles_labels(),ncol=2,loc='upper right',
               bbox_to_anchor=(.977,.97),frameon=False)
    fig.supxlabel('Azimuth (degrees)',fontsize=11)
    fig.savefig(Path(__file__).with_name('spread.png'),dpi=115)
    plt.close(fig)
