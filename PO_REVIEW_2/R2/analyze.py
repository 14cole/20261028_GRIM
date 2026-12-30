"""Replay from raw fields. All thresholds use full precision."""
from pathlib import Path
import csv
import math
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent


def read(file):
    with (OUT / file).open() as handle:
        return list(csv.DictReader(handle))


def write(file, rows):
    with (OUT / file).open("w") as handle:
        writer = csv.DictWriter(handle, lineterminator="\n", fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def db(f):
    return 10 * math.log10(4*math.pi*abs(f)**2)


def collar_results():
    families = defaultdict(dict)
    for r in read("fields.csv"):
        key = r["shape"], int(r["GHz"]), int(r["az_deg"]), r["pol"]
        obj = int(r["ppw"]), float(r["fraction"]), int(r["attached"])
        assert obj not in families[key]
        families[key][obj] = complex(float(r["re_m"]), float(r["im_m"]))
    assert len(families) == 2 * 4 * 37 * 2
    peak = defaultdict(lambda: -math.inf)
    for (shape, f, az, pol), a in families.items():
        assert len(a) == 12
        peak[shape, f] = max(peak[shape,f], db(a[28,1,1]))
    rows = []
    for (shape,f,az,pol), a in families.items():
        for label, frac in (("bare", 0), ("half", .5), ("three_quarters", .75)):
            def estimate(ppw):
                full = a[ppw,1,0]
                if frac == 0:
                    return full
                return full + (a[ppw,frac,1] - a[ppw,frac,0])
            ref = db(a[28,1,1])
            est = db(estimate(28))
            delta = est - ref
            ur = abs(ref - db(a[14,1,1]))
            ue = abs(est - db(estimate(14)))
            rows.append(dict(shape=shape,GHz=f,az_deg=az,el_deg=0,pol=pol,test=label,
                             ref_dBsm=ref,test_dBsm=est,error_dB=delta,
                             depth_dB=peak[shape,f]-ref,ref_change_dB=ur,test_change_dB=ue,
                             ref_stable=int(ur<=.5),both_stable=int(max(ur,ue)<=.5),
                             abs_complex_error_m=abs(a[28,1,1]-estimate(28))))
    write("collar_levels.csv",rows)
    return rows


def scores(rows, name, columns):
    groups = defaultdict(list)
    for row in rows:
        depth = float(row["depth_dB"])
        label = min(int(depth//10),4)
        band = f"{label*10}-{label*10+10}" if label < 4 else "40+"
        for cut in ("all", band):
            key = tuple(row[c] for c in columns) + (cut,)
            groups[key].append(row)
    result = []
    for k,v in groups.items():
        errs = np.abs([float(r["error_dB"]) for r in v])
        stat = dict(zip(columns+["depth_dB"],k))
        stat.update(samples=len(v),miss3=int((errs>3).sum()),miss05=int((errs>.5).sum()),
                    worst_abs_dB=max(errs))
        if "ref_stable" not in v[0]:
            for key in ("ref_stable","both_stable"):
                stat[key] = stat[key+"_miss3"] = stat[key+"_miss05"] = ""
        else:
            for screen in ("ref_stable","both_stable"):
                keep = np.array([bool(r[screen]) for r in v])
                stat[screen] = int(keep.sum())
                stat[screen+"_miss3"] = int((errs[keep]>3).sum())
                stat[screen+"_miss05"] = int((errs[keep]>.5).sum())
        result.append(stat)
    write(name,result)


def figure(rows, shape, freq, tests, title, output):
    # Each curve contains all samples, including any failed refinement checks.
    fig, axs = plt.subplots(2,2,figsize=(11,6.4),sharex=True,layout="constrained")
    for j, pol in enumerate(("VV","HH")):
        axs[0,j].set_title(pol)
        for i,(test,label,color) in enumerate(tests):
            data = sorted([r for r in rows if r["test"]==test and int(r["GHz"])==freq
                           and r["pol"]==pol and r.get("shape")==shape],key=lambda r:int(r["az_deg"]))
            assert len(data)==37
            def col(key):
                return np.array([float(r[key]) for r in data])
            x=col("az_deg")
            if not i:
                axs[0,j].plot(x,col("ref_dBsm"),c="#132630",lw=2.4,label="Reference")
            axs[0,j].plot(x,col("test_dBsm"),c=color,lw=1.3,label=label)
            axs[1,j].plot(x,col("error_dB"),c=color,lw=1.3)
            bad = np.array([not r.get("both_stable",1) for r in data])
            axs[1,j].scatter(x[bad],col("error_dB")[bad],s=18,c=color,marker="x")
        axs[1,j].axhspan(-3,3,facecolor="#e2efea",zorder=-1)
        axs[1,j].axhline(0,c="#34454b",lw=.7)
        axs[1,j].set_xlabel("Azimuth (degrees)")
        for ax in axs[:,j]:
            ax.set_xticks(np.arange(0,181,30))
            ax.grid(lw=.5,alpha=.3)
    axs[0,0].set_ylabel("Level (dBsm)")
    axs[1,0].set_ylabel("Test − reference (dB)")
    fig.legend(*axs[0,0].get_legend_handles_labels(), loc="outside lower center", ncol=4, fontsize=9)
    fig.suptitle(f"{title}  ·  {freq} GHz  ·  elevation 0°",fontsize=14)
    fig.savefig(OUT/output,dpi=135)
    plt.close(fig)


def transitions(rows):
    by_look = defaultdict(dict)
    for r in rows:
        k = r["shape"],r["GHz"],r["az_deg"],r["pol"]
        by_look[k][r["test"]] = r
    groups = defaultdict(list)
    for (shape,freq,az,pol), cases in by_look.items():
        for test in ("half", "three_quarters"):
            bare, candidate = cases["bare"], cases[test]
            for band in (str(freq), "all"):
                for screen, keep in [("all",True),("ref_stable",bare["ref_stable"]),
                                     ("all_stable",all(r["both_stable"] for r in cases.values()))]:
                    if keep:
                        groups[shape,band,pol,test,screen].append(
                            [abs(r["error_dB"]) for r in (bare,candidate)])
    output = []
    for (shape,band,pol,test,screen), data in groups.items():
        base,trial = np.array(data).T
        fixed = int(((base>3)&(trial<=3)).sum())
        lost = int(((base<=3)&(trial>3)).sum())
        output.append(dict(shape=shape,GHz=band,pol=pol,test=test,screen=screen,
                           samples=len(base),bare_miss3=int((base>3).sum()),
                           test_miss3=int((trial>3).sum()),fixed=fixed,lost=lost,net=fixed-lost,
                           increased_abs_error=int((trial>base).sum()),
                           within_half_dB=int((trial<=.5).sum())))
    write("transitions.csv",output)


def modes_and_resources():
    work = read("resources.csv")
    assert len(work)==96
    rows = []
    timing = defaultdict(dict)
    for r in work:
        m = int(r["modes_used"])
        # Coefficients of the indicator of one sixteenth of a revolution.
        f = 1/16
        loss = 1 - f*(1+2*np.sum(np.sinc(f*np.arange(1,m+1))**2))
        rows.append(dict(shape=r["shape"],GHz=r["GHz"],attached=r["attached"],
                         fraction=r["fraction"],ppw=r["ppw"],m=m,indicator_power_lost=loss))
        k = r["shape"],r["GHz"],r["ppw"]
        timing[k][float(r["fraction"]),int(r["attached"])] = float(r["wall_s"])
    write("mode_control.csv",rows)
    costs = []
    for (shape,f,ppw), t in timing.items():
        for label, frac in (("half",.5),("three_quarters",.75)):
            extra = t[frac,1]+t[frac,0]
            costs.append(dict(shape=shape,GHz=f,ppw=ppw,test=label,
                              bare_s=t[1,0],full_s=t[1,1],additional_s=extra,
                              piece_total_s=t[1,0]+extra))
    write("costs.csv",costs)
    counts = []
    for capacity in (32,64):
        for copies in (1,2,3):
            n = math.isqrt(capacity*10**9//(16*copies))
            assert 16*n*n*copies <= capacity*10**9 < 16*(n+1)**2*copies
            counts.append(dict(decimal_GB=capacity,complex128_square_buffers=copies,
                               largest_dimension_ignoring_overhead=n,matrix_bytes=16*n*n*copies))
    write("ceiling.csv",counts)


def main():
    blocks = read("block_levels.csv")
    prev = {(r["GHz"],r["sector_count"],r["test"],r["az_deg"],r["pol"]):r
            for r in blocks if r["n"]=="1"}
    for r in blocks:
        if r["n"]=="2":
            other = prev[r["GHz"],r["sector_count"],r["test"],r["az_deg"],r["pol"]]
            r["ref_change_dB"] = abs(float(r["direct_dBsm"])-float(other["direct_dBsm"]))
            r["test_change_dB"] = abs(float(r["test_dBsm"])-float(other["test_dBsm"]))
            r["ref_stable"] = int(r["ref_change_dB"]<=.5)
            r["both_stable"] = int(max(r["ref_change_dB"],r["test_change_dB"])<=.5)
    write("block_refinement.csv",[r for r in blocks if r["n"]=="2"])
    scores(blocks,"block_counts.csv",["n","GHz","sector_count","test","pol"])
    for r in blocks:
        r["ref_dBsm"] = r["direct_dBsm"]
        r["test"] += r["sector_count"]
    for freq in (1,3):
        for n in (1,2):
            figure([r for r in blocks if int(r["n"])==n],None,freq,
                   [("restrict_full_inverse1","Restricted inverse, 1 sector","#ae4820"),
                    ("restrict_full_inverse4","Restricted inverse, 4 sectors","#2467b1"),
                    ("F44","F4, 4 sectors","#1f927c")],
                   f"Cylinder identity test, {288*n*n} triangles",f"identity_{n}_{freq}.png")
    rows = collar_results()
    scores(rows,"collar_counts.csv",["shape","GHz","test","pol"])
    scores(rows,"collar_totals.csv",["shape","test","pol"])
    for shape in ("square","taper"):
        for freq in (1,3,5,10):
            figure(rows,shape,freq,[("bare","Bare","#847e80"),("half","Half","#ae4820"),
                   ("three_quarters","Three quarters","#2467b1")],
                   f"Collar test, {shape}",f"{shape}_{freq}.png")
    transitions(rows)
    modes_and_resources()


if __name__=="__main__":
    main()
