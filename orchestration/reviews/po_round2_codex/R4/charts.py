"""Render all 24 azimuths in every sphere cut, with no smoothing."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent


def plot(data):
    ink, po, ghost = '#192c42','#b64b13','#006e80'
    plt.rcParams.update({"font.size":10,"text.color":ink,"axes.labelcolor":ink,
                         "xtick.color":ink,"ytick.color":ink,"axes.edgecolor":"#c9d5e1",
                         "axes.spines.right":False,"axes.spines.top":False})
    for mm in np.unique(data["radius_mm"]):
        for count in np.unique(data['triangles']):
            rows = data[(data['radius_mm']==mm)&(data['triangles']==count)]
            fig, axes = plt.subplots(4,4,figsize=(15,10),sharex=True)
            fig.subplots_adjust(top=.86,bottom=.085,left=.073,right=.98,hspace=.31,wspace=.26)
            fig.text(.073,.95, f"Conducting sphere   /   {mm} mm radius", fontsize=20, weight="bold")
            fig.text(.073,.916, f"{count:,} triangles    •    24 sampled azimuths    •    Shading marks ±3 dB")
            legend = [Line2D([0],[0],color=c,ls=ls,lw=2,label=t) for t,c,ls in
                      [("Mie",ink,":"),("PO",po,"-"),("GHOST option",ghost,"-"),("VV",ink,"-"),("HH",ink,"--")]]
            fig.legend(handles=legend,loc="upper right",bbox_to_anchor=(.986,.974),ncol=5,frameon=False)
            for j,f in enumerate(np.unique(rows['GHz'])):
                axes[0,j].set_title(f"{f} GHz",weight="bold",color=ink,pad=12)
                for i,el in enumerate([0,21]):
                    top,bot = axes[2*i:2*i+2,j]
                    sub = rows[(rows['GHz']==f)&(rows['el_deg']==el)]
                    db = sub['Mie_dBsm'][0]
                    bot.axhspan(-3,3,color="#e2f1ea")
                    bot.axhline(0,color=ink,ls=":",lw=1)
                    if j==0:
                        top.set_ylabel(f"Elevation {el}°\nLevel (dBsm)",weight="bold")
                        bot.set_ylabel("Test − Mie (dB)")
                    for pol,ls in [('VV','-'),('HH','--')]:
                        one = np.sort(sub[sub['pol']==pol], order='az_deg')
                        for name,color in [('PO',po),('GHOST_option',ghost)]:
                            for ax,col in [(top,'_dBsm'),(bot,'_minus_Mie_dB')]:
                                ax.plot(one["az_deg"],one[name+col],lw=2 if pol=="VV" else 1.2,
                                        c=color,ls=ls,alpha=.76 if pol=="VV" else 1)
                    top.axhline(db,color=ink,ls=":",lw=1.6)
                    for ax in [top,bot]:
                        ax.set_xticks([0,90,180,270,345])
                        ax.set_xlim(0,345)
                        ax.yaxis.set_major_locator(MaxNLocator(5))
                        ax.grid(axis='y',alpha=.22)
                        ax.tick_params(length=2)
            fig.supxlabel("Azimuth (degrees)",y=.025,fontsize=11)
            fig.savefig(HERE/f"sphere_{mm}_{count}.png",dpi=120)
            plt.close(fig)
