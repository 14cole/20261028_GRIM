"""Test distance to the nearest fin plane across elevations, on separate geometries."""
import sys
from pathlib import Path
import importlib.util

HERE = Path(__file__).resolve().parent
source = importlib.util.spec_from_file_location("grazing", HERE.parent / "R3/test.py")
grid = importlib.util.module_from_spec(source)
source.loader.exec_module(grid)
import numpy as np


def scale(shape, panels):
    # Change the whole aspect ratio on the second held-out control.
    if shape == "straight":
        return np.round(panels * [.9, 1.25, .9], 13)
    return panels


if __name__ == "__main__" and len(sys.argv)>1:
    grid.generate(Path(sys.argv[1]), sys.argv[2:], HERE, scale)


def evaluate():
    import csv
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    models = ("four", "wing", "straight")
    cutoffs = [0, 2, 5, 8, 10]
    az, el = np.meshgrid(grid.AZ, grid.EL, indexing="ij")
    vertical = np.degrees(np.arcsin(np.abs(np.cos(np.radians(el)) * np.cos(np.radians(az)))))
    planes = np.minimum(el, vertical)
    data = {}
    for shape in models:
        path = HERE.parent / "R3" if shape == "wing" else HERE
        field = lambda k: grid.db(np.load(path / f"{shape}_{k}.npy"))
        po, coarse, ref = map(field, ("PO", 2, 3))
        assert po.shape == coarse.shape == ref.shape == (2, 30, 5, 2)
        angle = el if shape == "wing" else planes
        data[shape] = po, ref, abs(ref - coarse), ref.max(axis=1, keepdims=True) - ref, angle

    def counts(shape, p, cutoff, lo=0, hi=np.inf):
        po, ref, change, depth, distance = data[shape]
        valid = (change[..., p] <= .5) & (depth[..., p] >= lo) & (depth[..., p] < hi)
        bad = abs(po[..., p] - ref[..., p]) > 3
        alarm = distance[None, :, :] <= cutoff
        return [int((valid & k).sum()) for k in (bad & alarm, ~bad & alarm, bad & ~alarm, ~bad & ~alarm)]

    def objective(p, cutoff):
        tp, fp, fn, tn = counts("four", p, cutoff)
        return tp/(tp+fn) - fp/(fp+tn)

    with (HERE / "distance.csv").open("w") as out, (HERE / "elevations.csv").open("w") as samples:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("shape pol cutoff_deg selected low_dB high_dB hit false_alarm missed clear".split())
        raw = csv.writer(samples, lineterminator="\n")
        raw.writerow("shape GHz az el pol PO_dBsm EFIE_dBsm delta_dB depth_dB movement_dB plane_deg alarm".split())
        for p, pol in enumerate(("VV", "HH")):
            selected = max(cutoffs, key=lambda c: objective(p, c))
            for shape in models:
                print(shape, pol, selected, counts(shape, p, selected))
                for cutoff in cutoffs:
                    for lo,hi in [(0,10),(10,20),(20,30),(30,40),(40,np.inf),(0,np.inf)]:
                        writer.writerow([shape,pol,cutoff,int(cutoff==selected),lo,hi,*counts(shape,p,cutoff,lo,hi)])
                po, ref, change, depth, angle = data[shape]
                for i, j, k in np.ndindex(po.shape[:3]):
                    q = i,j,k,p
                    raw.writerow([shape,grid.FREQ[i],az[j,k],el[j,k],pol,po[q],ref[q],po[q]-ref[q],
                                  depth[q],change[q],angle[j,k],int(angle[j,k]<=selected)])

    for shape in models:
        po, ref, change, depth, angle = data[shape]
        fig, axes = plt.subplots(8, 5, figsize=(15, 13), sharex=True, layout="constrained")
        for i, p, k in np.ndindex(2, 2, 5):
            q = i, slice(None), k, p
            row = 4*i+2*p
            top, bottom = axes[row:row+2,k]
            top.plot(grid.AZ, ref[q], color="#153453", label="EFIE")
            top.plot(grid.AZ, po[q], color="#cb643a", label="PO")
            bottom.axhspan(-3,3,color="#dbeae4")
            diff = po[q] - ref[q]
            bottom.plot(grid.AZ,diff,color="#6b438a")
            flag = change[q] > .5
            bottom.scatter(grid.AZ[flag], diff[flag], s=25, facecolors="none", edgecolors="black")
            for axis in (top,bottom):
                axis.grid(alpha=.2)
                axis.set_xticks([0,90,180,270])
            if not k:
                top.set_ylabel(f"{grid.FREQ[i]:g} GHz · {('VV','HH')[p]}\nLevel (dBsm)")
                bottom.set_ylabel("PO − EFIE (dB)")
            if row == 0: top.set_title(f"{grid.EL[k]}° elevation")
            if row == 6: bottom.set_xlabel("Azimuth (degrees)")
        axes[0,0].legend(fontsize=8,ncol=2)
        fig.suptitle(f"{shape.capitalize()} · open circles mark reference movement above 0.5 dB")
        fig.savefig(HERE / f"{shape}_elevations.png",dpi=120)
        plt.close(fig)


if __name__ == "__main__" and len(sys.argv)==1:
    evaluate()
