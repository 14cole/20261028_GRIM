"""Plot exported artist values and signed differences for the six-row redraw."""
import csv
import os
from pathlib import Path
import tempfile

HERE = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(MPLBACKEND="Agg",MPLCONFIGDIR=tmp,XDG_CACHE_HOME=tmp,OPENBLAS_NUM_THREADS="1")
    import matplotlib.pyplot as plt
    with (HERE/"levels.csv").open() as fp:
        rows = list(csv.DictReader(fp))
    fig,ax = plt.subplots(2,2,figsize=(10,5),sharex=True,layout="constrained",
                           gridspec_kw={"height_ratios":[2,1]})
    for j,pol in enumerate(["VV","HH"]):
        ax[0,j].set_title(f"{pol} after the 5 + 1 transfers")
        for i in range(1,7):
            chosen = [r for r in rows if r["stage"]=="5plus1_all" and r["file"]==f"box_{i}" and r["pol"]==pol]
            angles = [float(r["az_deg"]) for r in chosen]
            for k,key in enumerate(["plotted_dBsm","difference_dB"]):
                ax[k,j].plot(angles,[float(r[key]) for r in chosen],marker=".",lw=.8,label=f"Box {i}")
                ax[k,j].grid(alpha=.16)
        ax[1,j].set_ylim(-1e-14,1e-14)
        ax[1,j].set_xlabel("Azimuth (degrees)")
        ax[1,j].set_xticks([0,60,120,180,240,300,330])
    ax[0,0].set_ylabel("Plotting (dBsm)")
    ax[1,0].set_ylabel("Plotting − file (dB)")
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc="outside upper center",ncol=6,fontsize=9)
    fig.savefig(HERE/"redraw.png",dpi=125)
