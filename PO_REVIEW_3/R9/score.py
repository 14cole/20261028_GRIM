"""Compare each method with itself, and each untransformed prediction with stock."""
from collections import defaultdict
import csv
from inputs import HERE, np, get
from solve import CASES


def records():
    data = {k:np.load(HERE/f"fields_{k}.npz") for k in ("stock","align","planar","both","hand","signed")}
    db = lambda z:10*np.log10(4*np.pi*abs(z)**2)
    for case in CASES:
        t,az,el = get(case)
        for method, fields in data.items():
            if method=="stock" or case+"_base" not in fields:
                continue
            base, trial = (db(d[case+"_base"]) for d in (data["stock"],fields))
            for change in ("turn","mirror","diagonal"):
                key=case+"_"+change
                if key not in fields:
                    continue
                moved,other=(db(d[key]) for d in (data["stock"],fields))
                for (i,j),v in np.ndenumerate(base):
                    yield dict(case=case,faces=len(t),method=method,test=change,az_deg=az[i],
                               el_deg=el,GHz=10,pol=("VV","HH")[j],
                               stock_dBsm=v,stock_moved_dBsm=moved[i,j],
                               delta_dB=moved[i,j]-v,depth_dB=max(base[:,j])-v,
                               trial_dBsm=trial[i,j],trial_moved_dBsm=other[i,j],
                               trial_delta_dB=other[i,j]-trial[i,j],trial_depth_dB=max(trial[:,j])-trial[i,j],
                               baseline_shift_dB=trial[i,j]-v)


def summarize(output,header,groups):
    with (HERE/output).open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow([*header,"n","stock_over3","trial_over3","gained","lost","baseline_shift_over3",
                    "max_abs_stock_dB","max_abs_trial_dB","max_abs_baseline_shift_dB"])
        for key, samples in sorted(groups.items()):
            a,b,c = abs(np.array(samples)).T
            w.writerow([*key,len(a),sum(a>3),sum(b>3),sum((a>3)&(b<=3)),sum((b>3)&(a<=3)),
                        sum(c>3),max(a),max(b),max(c)])


def figures(samples):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for name,panels in [
        ("turn",[("39","align","turn"),("example","align","turn"),("101","align","turn"),("136","align","turn")]),
        ("diagonal",[(case,"planar","diagonal") for case in CASES[1:]]),
        ("mirror",[(case,"hand","mirror") for case in CASES]),
        ("both",[(case,"both","mirror") for case in CASES[1:]]),
        ("signed",[(case,"signed","diagonal") for case in CASES[1:]]),
        ("final_turn",[(case,("hand" if case=="39" else "signed"),"turn") for case in CASES]),
        ("final_mirror",[(case,("hand" if case=="39" else "signed"),"mirror") for case in CASES])]:
        n=len(panels)
        fig,axes = plt.subplots(4,n,figsize=(n*3.8,8),sharex="col",layout="constrained")
        for j,(case,method,change) in enumerate(panels):
            axes[0,j].set_title(("Example" if case=="example" else f"Mesh {case}")+" · "+change)
            for i,p in [(0,"VV"),(2,"HH")]:
                ax,err = axes[i:i+2,j]
                v = samples[case,method,change,p]
                extract = lambda key:np.array([a[key] for a in v])
                az = extract("az_deg")
                for key,marker,col,label in [
                    ("stock_dBsm","o","#345066","Stock"),
                    ("stock_moved_dBsm","x","#ad4121","Stock changed"),
                    ("trial_dBsm","s","#087751","Trial"),
                    ("trial_moved_dBsm",".","#087751","Trial changed")]:
                    opts = dict(facecolors="none",edgecolors=col,s=50) if marker in "os" else dict(color=col,s=22)
                    ax.scatter(az,extract(key),marker=marker,label=label,**opts)
                err.axhspan(-3,3,color="#e6f0ee")
                err.scatter(az,extract("delta_dB"),marker="x",color="#ad4121",s=22,label="Change, stock")
                err.scatter(az,extract("trial_delta_dB"),marker=".",color="#087751",s=22,label="Change, trial")
                err.scatter(az,extract("baseline_shift_dB"),marker="+",color="#494383",s=24,label="Trial minus stock, original")
                ax.set_ylabel(p+" (dBsm)")
                err.set_ylabel("Change (dB)")
                for a in (ax,err):
                    a.grid(alpha=.2)
            axes[3,j].set_xlabel("Base azimuth (degrees)")
        fig.legend(handles=[*axes[0,0].collections,*axes[1,0].collections],loc="outside upper center",
                   ncol=4,fontsize=8)
        fig.savefig(HERE/(name+".png"),dpi=125)
        plt.close(fig)


def costs():
    methods = ["stock","align","planar","both","hand","signed"]
    data = {m:list(csv.DictReader((HERE/f"cost_{m}.csv").open())) for m in methods}
    with (HERE/"cost.csv").open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["method","calls","prep_s","stock_cpu_s","trial_cpu_s","stock_peak_MiB","trial_peak_MiB"])
        for method in methods[1:]:
            trial = data[method]
            ids = {(r["shape"],r["version"]) for r in trial}
            stock = [r for r in data["stock"] if (r["shape"],r["version"]) in ids]
            if len(trial)!=len(stock):
                raise ValueError("unmatched costs")
            for t,b in zip(trial,stock,strict=True):
                if (t["shape"],t["version"],t["parts"],t["open"])!=(b["shape"],b["version"],b["parts"],b["open"]):
                    raise ValueError("changed components")
                if abs(float(t["area_m2"])/float(b["area_m2"])-1)>1e-8:
                    raise ValueError("surface area changed")
            w.writerow([method,len(trial),sum(float(x["pre_cpu_s"]) for x in trial),
                        *(sum(float(x["cpu_s"]) for x in a) for a in (stock,trial)),
                        *(max(float(x["peak_MiB"]) for x in a) for a in (stock,trial))])


def r2(rows):
    """Confirm that the extended run reproduces the 46 stock R2 transformation levels."""
    with (HERE.parent/"R2/evidence/levels.csv").open() as fp:
        known = [r for r in csv.DictReader(fp) if r["test"] in {"turn","mirror","diagonal"}]
    if len(known)!=46:
        raise ValueError("unexpected R2 reference size")
    with (HERE/"r2.csv").open("w",newline="") as fp:
        writer = csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        for old in known:
            method = "signed" if old["test"]=="diagonal" else "hand"
            selected = [r for r in rows if r["method"]==method and r["test"]==old["test"] and
                        r["faces"]==int(old["triangles"]) and r["az_deg"]==float(old["az_deg"]) and
                        r["el_deg"]==float(old["el_deg"]) and r["pol"]==old["pol"]]
            if len(selected)!=1:
                raise ValueError("R2 score missing or duplicated")
            x=selected[0]
            np.testing.assert_allclose([x["stock_dBsm"],x["stock_moved_dBsm"]],
                                       [float(old["base_dBsm"]),float(old["test_dBsm"])],
                                       atol=1e-8,rtol=0)
            writer.writerow(x)


def report():
    rows = list(records())
    samples, totals, depth = (defaultdict(list) for _ in range(3))
    with (HERE/"levels.csv").open("w",newline="") as fp:
        w = csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    header = ["case","method","test","pol"]
    for row in rows:
        key = tuple(row[k] for k in header)
        samples[key].append(row)
        item = [row[k] for k in ("delta_dB","trial_delta_dB","baseline_shift_dB")]
        totals[key].append(item)
        depth[(*key,int(row["depth_dB"]//10)*10)].append(item)
    summarize("summary.csv",header,totals)
    summarize("depth.csv",[*header,"stock_depth_lower_dB"],depth)
    changes, shifts = defaultdict(list), defaultdict(list)
    for row in rows:
        item = [row[k] for k in ("delta_dB","trial_delta_dB","baseline_shift_dB")]
        changes[row["method"],row["test"]].append(item)
        if row["test"]==("diagonal" if row["method"]=="planar" else "turn"):
            shifts[row["method"],].append([0.,0.,item[-1]])
    summarize("by_test.csv",["method","test"],changes)
    with (HERE/"baseline.csv").open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["method","unique_samples","shift_over3","largest_abs_shift_dB"])
        for key,seq in sorted(shifts.items()):
            vals=np.abs(np.array(seq)[:,-1])
            w.writerow([*key,len(seq),sum(vals>3),max(vals)])
    selected = [r for r in rows if r["method"]==("hand" if r["case"]=="39" else "signed")]
    with (HERE/"selected.csv").open("w",newline="") as fp:
        w = csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(selected)
    costs()
    r2(rows)
    figures(samples)


if __name__=="__main__":
    report()
