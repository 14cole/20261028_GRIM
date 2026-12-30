"""Read the external acceptance test levels and summarize all sampled azimuths."""
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def render(folder):
    bins, samples = defaultdict(list), defaultdict(list)
    with (folder/"levels.csv").open() as fp:
        for row in csv.DictReader(fp):
            n, f, p = row["test"], float(row["GHz"]), row["pol"]
            bins[n,f,p,int(float(row["below_peak_dB"])//10)*10].append(abs(float(row["difference_dB"])))
            samples[n,f,p].append([float(row[k]) for k in
                                  ["az_deg","base_dBsm","test_dBsm","difference_dB"]])
    with (folder/"depth.csv").open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["test","GHz","pol","depth_lower_dB","samples","over3","max_abs_change_dB"])
        for k,d in sorted(bins.items()):
            w.writerow([*k,len(d),sum(e>3 for e in d),max(d)])
    for label, group in [
        ("frequency", [("joint_8.835",3.4,"8.835 mm joint"),("mixed",1.018,"Mixed coating"),
                       ("mixed",10.,"Mixed coating")]),
        ("motion", [("turn",10.,"Turn 33°"),("mirror",10.,"Mirror x"),("diagonal",10.,"Flip diagonals")])]:
        fig, axes = plt.subplots(4,3,figsize=(12,9),sharex="col",layout="constrained")
        for j,(name,f,title) in enumerate(group):
            axes[0,j].set_title(f"{title}, {f:g} GHz")
            for i,pol in [(0,"VV"),(2,"HH")]:
                ax, err = axes[i:i+2,j]
                a, x, y, d = np.array(samples[name,f,pol]).T
                ax.scatter(a,x,marker="o",s=56,facecolors="none",edgecolors="#183e69",label="Base")
                ax.scatter(a,y,marker="x",s=24,color="#b4481e",label="Test")
                err.axhline(0,color="0.4",lw=.7)
                if name != "mixed":
                    err.axhspan(-3,3,color="#e3efef")
                err.scatter(a,d,s=24,color="#8e2854")
                ax.set_ylabel(pol+" (dBsm)")
                err.set_ylabel("Change (dB)")
                for tile in (ax,err):
                    tile.grid(alpha=.2)
            axes[3,j].set_xlabel("Base azimuth (degrees)")
        axes[0,0].legend(ncol=2,fontsize=8)
        fig.savefig(folder/(label+".png"),dpi=125)
        plt.close(fig)


if __name__ == "__main__":
    render(Path(__file__).resolve().parent/"evidence")
