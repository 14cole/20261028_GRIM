"""Score both implementations against their own unchanged input and check baseline drift."""
from collections import defaultdict
import csv
import gzip
from experiments import RESULTS, np


def records():
    with gzip.open(RESULTS/"levels.csv.gz","rt") as f:
        for row in csv.DictReader(f):
            yield {k:(v if k in ("test","pol") else float(v)) for k,v in row.items()}


def summarize(path, keys, groups):
    with (RESULTS/path).open("w",newline="") as fp:
        writer = csv.writer(fp,lineterminator="\n")
        writer.writerow([*keys,"n","stock_over_3dB","trial_over_3dB","gained","lost",
                         "stock_over_1e-6dB","trial_over_1e-6dB","stock_max_abs_dB",
                         "trial_max_abs_dB","max_base_drift_dB"])
        for k,rows in sorted(groups.items()):
            a,b,d = np.abs(np.asarray(rows)).T
            bad,failed = a>3,b>3
            writer.writerow([*k,len(rows),sum(bad),sum(failed),sum(bad & ~failed),sum(failed & ~bad),
                             sum(a>1e-6),sum(b>1e-6),max(a),max(b),max(d)])


def charts(samples):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for label, panels in [
            ("steps",[("A-6",7.,"A, −6 μm"),("B+0",1.8,"B, cutoff"),("C+0",9.8,"C, cutoff")]),
            ("metal",[("skew_mix",4.593,"Skew prism"),("taper_mix",4.593,"Tapered prism"),
                      ("unchanged",1.018,"501 rows"),("split",10.,"Batch limit")]),
            ("repeat",[("R8_1",3.4,"Original, one bounce"),("R8_auto",3.4,"Original, auto")])]:
        n = len(panels)
        fig,axes = plt.subplots(4,n,figsize=(4*n,8.5),layout="constrained",sharex="col")
        for j,(case,f,title) in enumerate(panels):
            axes[0,j].set_title(f"{title} at {f:g} GHz")
            for i,pol in [(0,"VV"),(2,"HH")]:
                level,delta=axes[i:i+2,j]
                rows = samples[case,round(f,6),pol]
                a,r,s,c,e,g = np.array(rows).T
                level.scatter(a,r,facecolors="none",edgecolors="#2e475f",s=40,label="Base")
                level.scatter(a,s,s=18,marker="x",color="#b74628",label="Stock")
                level.scatter(a,c,s=5,color="#007a71",label="Trial")
                if label!="metal":
                    delta.axhspan(-3,3,color="#e5efed")
                delta.scatter(a,e,s=18,marker="x",color="#b74628")
                delta.scatter(a,g,s=8,color="#007a71")
                level.set_ylabel(pol+" (dBsm)")
                delta.set_ylabel("Change (dB)")
                for ax in (level,delta):
                    ax.grid(alpha=.17)
            axes[3,j].set_xlabel("Azimuth (degrees)")
        axes[0,0].legend(fontsize=8,ncol=3,handletextpad=0,columnspacing=.3)
        fig.savefig(RESULTS/(label+".png"),dpi=125)
        plt.close(fig)


def jump_table(samples):
    # A geometry perturbation has no exact zero-change law. Report separately.
    with (RESULTS/"jump.csv").open("w",newline="") as fp:
        writer = csv.writer(fp,lineterminator="\n")
        writer.writerow(["shape","GHz","az_deg","el_deg","pol","cutoff_trial_dBsm",
                         "next_trial_dBsm","change_dB","depth_dB"])
        from experiments import BLIND
        for name,(*_,f,el) in BLIND.items():
            for p in ("VV","HH"):
                x = np.array(samples[name+"+0",f,p])
                y = np.array(samples[name+"+1",f,p])
                np.testing.assert_array_equal(x[:,0],y[:,0])
                peak = max(x[:,3])
                for az,a,b in zip(x[:,0],x[:,3],y[:,3]):
                    writer.writerow([name,f,az,el,p,a,b,b-a,peak-a])


def report():
    samples, depth, general = (defaultdict(list) for _ in range(3))
    for row in records():
        name, f, p = row["test"], row["GHz"], row["pol"]
        change = row["change_dB"],row["trial_change_dB"],row["trial_base_dBsm"]-row["base_dBsm"]
        general[name,p].append(change)
        depth[name,p,int(row["depth_dB"]//10)*10].append(change)
        samples[name,round(f,6),p].append([row[k] for k in
            ("az_deg","base_dBsm","stock_dBsm","trial_dBsm","change_dB","trial_change_dB")])
    summarize("summary.csv",["test","pol"],general)
    summarize("depth.csv",["test","pol","base_depth_lower_dB"],depth)
    jump_table(samples)
    charts(samples)


if __name__=="__main__":
    report()
