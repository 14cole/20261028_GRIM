"""Aggregate raw observations with per-frequency peaks and lower-inclusive 10 dB bins."""
from collections import defaultdict
from shapes import csv, HERE, np
import matplotlib.pyplot as plt


def rows(name):
    with (HERE / name).open() as fp:
        return list(csv.DictReader(fp))


def summaries():
    cases = rows("shapes.csv")
    assert len(cases)==1000 and [int(r["case"]) for r in cases]==list(range(1000))
    with (HERE/"summary.csv").open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["family","irregular","multi","samples","exceptions","open","part_mismatch",
                    "tip_count","missed_tip","affected_shapes","smooth_extra","outlines_checked",
                    "outlines_missing","radius_off_over1pct","span_off_over1pct"])
        groups = defaultdict(list)
        for row in cases:
            for key in [(row["family"], row["irregular"], int(row["solids"])>1),("all","all","all")]:
                groups[key].append(row)
        for k in sorted(groups):
            g = groups[k]
            nums = lambda tag: np.array([float(r[tag]) for r in g if r[tag]!=""])
            w.writerow([*k,len(g),sum(bool(r["exception"]) for r in g), sum(nums("open_parts")>0),
                        sum(r["parts"]!=r["solids"] for r in g), int(sum(nums("tips"))),
                        int(sum(nums("missed_tip"))), sum(nums("missed_tip")>0),
                        int(sum(nums("unexpected_smooth"))), len(nums("found")), sum(nums("found")==0),
                        sum(abs(nums("radius_error_pct"))>1),sum(abs(nums("span_error_pct"))>1)])
    laws = rows("laws.csv")
    assert len(laws)==2460
    counts = defaultdict(list)
    for r in laws:
        key = r["test"],r["base_pol"],10*int(float(r["base_depth_dB"])//10)
        counts[key].append(abs(float(r["difference_dB"])))
    with (HERE/"depth.csv").open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["test","pol","depth_lower_dB","samples","over3","median_abs_dB","max_abs_dB"])
        for k in sorted(counts):
            d = np.array(counts[k])
            w.writerow([*k,len(d),sum(d>3),np.median(d),d.max()])
    return laws


def graph(laws):
    fig, axes = plt.subplots(2,2,figsize=(10.5,5.6),layout="constrained",sharex=True)
    for col, test in enumerate(("mirror","turn")):
        pool = [r for r in laws if r["test"]==test]
        r = max(pool,key=lambda row:abs(float(row["difference_dB"])))
        case, freq = r["case"], r["base_GHz"]
        top, low = axes[:,col]
        top.set_title(f'{test.capitalize()} · case {case}, {float(freq):g} GHz')
        low.axhspan(-3,3,color="#e4efee")
        for pol,c,mark in [("VV","#116885","o"),("HH","#a83921","^")]:
            g = [a for a in pool if a["case"]==case and a["base_GHz"]==freq and a["base_pol"]==pol]
            extract = lambda tag: np.array([float(s[tag]) for s in g])
            x = extract("base_az_deg")
            top.scatter(x,extract("base_dBsm"),s=60,marker=mark,color=c,facecolors="none",label=pol+" base")
            top.scatter(x,extract("test_normalized_dBsm"),s=15,marker=mark,color=c,label=pol+" test")
            low.scatter(x,extract("difference_dB"),s=32,marker=mark,color=c)
        for ax in (top,low):
            ax.grid(alpha=.2)
            ax.set_xticks([11,37,79.5,103,161,213])
        low.set_xlabel("Original azimuth (degrees)")
    axes[0,0].set_ylabel("Level (dBsm)")
    axes[1,0].set_ylabel("Change (dB)")
    axes[0,0].legend(fontsize=8,ncol=2)
    fig.suptitle("Largest discrepancies under rigid transformations · elevation 13°")
    fig.savefig(HERE/"laws.png",dpi=135)
    plt.close(fig)


def outlines():
    d = rows("profiles.csv")
    fig, ax = plt.subplots(figsize=(9, 3.7),layout="constrained")
    for k in dict.fromkeys(r["rotation_about_y_deg"] for r in d):
        points = np.array([[float(r["station_m"]),float(r["radius_m"])] for r in d
                           if r["rotation_about_y_deg"]==k])
        ax.plot(points[:,0],points[:,1]*1000,label=k+"°",lw=2 if k=="0" else 1.3)
    ax.axhline(float(d[0]["true_max_m"])*1e3,color="black",ls="--",lw=.9,label="Body maximum")
    ax.legend(ncol=4,fontsize=8)
    ax.grid(alpha=.18)
    ax.set(title="Case 52 · extracted outlines after rotation about the long axis",
           xlabel="Station along y (m)",ylabel="Extracted radius (mm)")
    fig.savefig(HERE/"profiles.png",dpi=135)
    plt.close(fig)


if __name__=="__main__":
    graph(summaries())
    outlines()
