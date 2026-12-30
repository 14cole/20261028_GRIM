"""Plot both co-polarizations and every look, preserving unsettled reference rows."""
from controls import BASE,CONTROLS,FREQ,AZ,EL,POLS,np,csv
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def rows(file):
    with (BASE/file).open() as h:
        yield from csv.DictReader(h)


def angular():
    grouped=defaultdict(list)
    for r in rows("levels.csv"):
        k=r["shape"],int(r["GHz"]),float(r["el_deg"]),r["pol"],r["method"]
        grouped[k].append(r)
    for name,(order,*_) in CONTROLS.items():
        species=[("PO","PO","#888591","-"),
                 ("restricted","Without local correction","#c45427","-"),
                 (f"corrected_{order//2-1}",f"{order-1} modes","#4264ac","-"),
                 ("full",f"All {order} modes","#07836c","--")]
        for freq in FREQ:
            fig,axes=plt.subplots(4,2,figsize=(13,10),sharex=True,layout="constrained")
            for i,el in enumerate(EL):
                for j,pol in enumerate(POLS):
                    ax,bx=axes[2*i:2*i+2,j]
                    ax.set_title(f"{pol}   ·   elevation {int(el)}°",fontsize=11)
                    for method,label,color,style in species:
                        data=sorted(grouped[name,freq,el,pol,method],key=lambda v:int(v["az_deg"]))
                        def col(key):
                            return np.array([float(r[key]) for r in data])
                        np.testing.assert_array_equal(col("az_deg"),AZ)
                        if method=="PO":
                            ax.plot(AZ,col("ref_dBsm"),lw=2.4,c="#1d2c31",label="Direct EFIE")
                            bad=col("settled")==0
                            ax.scatter(AZ[bad],col("ref_dBsm")[bad],marker="x",s=11,color="#b22455",
                                       label="Unsettled reference",zorder=6)
                        ax.plot(AZ,col("result_dBsm"),lw=1.2,color=color,ls=style,label=label)
                        bx.plot(AZ,col("error_dB"),lw=1.25,color=color,ls=style)
                    bx.axhspan(-3,3,color="#e6eee4",zorder=-1)
                    for panel in (ax,bx):
                        panel.grid(alpha=.25)
                        panel.set_xticks(np.arange(0,361,45))
                        panel.set_xlim(0,360)
                    if not j:
                        ax.set_ylabel("Level (dBsm)")
                        bx.set_ylabel("Test − EFIE (dB)")
                    if i==1:
                        bx.set_xlabel("Azimuth (degrees)")
            fig.legend(*axes[0,0].get_legend_handles_labels(),loc="outside lower center",ncol=3,fontsize=10)
            fig.suptitle(f"{name.capitalize()}   ·   {freq} GHz   ·   fixed conducting surface")
            fig.savefig(BASE/f"{name}_{freq}.png",dpi=120)
            plt.close(fig)


def convergence():
    table=list(rows("summary.csv"))
    fig,axes=plt.subplots(1,3,sharey=True,figsize=(11.8,4.6),layout="constrained")
    for j,(name,(nr,*_)) in enumerate(CONTROLS.items()):
        ax=axes[j]
        for freq,color in zip(FREQ,("#aa403d","#1d739e","#228350","#8860be")):
            subset=[r for r in table if r["shape"]==name and r["GHz"]==str(freq) and
                    r["pol"]=="both" and r["method"] not in ("PO","restricted")]
            events=sorted((nr if r["method"]=="full" else 2*int(r["method"].split("_")[-1])+1,
                           (1-int(r["settled_miss05"])/int(r["settled"]))*100)
                          for r in subset)
            modes,rates=zip(*events)
            ax.plot(modes,rates,"o-",ms=4.5,lw=1.6,color=color,label=f"{freq} GHz")
        ax.axhline(95,lw=.9,ls="--",color="#364647")
        ax.set_title(name.capitalize())
        ax.set_xticks(modes)
        ax.set_xlabel("Retained signed modes")
        ax.grid(alpha=.28)
        ax.set_ylim(-3,104)
    axes[0].set_ylabel("Settled samples within 0.5 dB of EFIE (%)")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="outside lower center",ncol=4)
    fig.suptitle("Fourier truncation of the discrete body inverse")
    fig.savefig(BASE/"convergence.png",dpi=145)


if __name__=="__main__":
    convergence()
    angular()
