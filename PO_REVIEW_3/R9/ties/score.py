"""Evaluate level consistency, phase differences, cancellation and runtime."""
import csv
from collections import defaultdict
from replay import OUT, CASES, fixture, versions, np

METHODS = ("stock","signed","pair")


def db(v):
    if not np.isfinite(v).all() or not (abs(v)>0).all():
        raise ValueError("zero or invalid sample")
    return 10*np.log10(4*np.pi*abs(v)**2)


def write(name, rows):
    with (OUT/name).open("w",newline="") as fp:
        log = csv.DictWriter(fp, fieldnames=list(rows[0]),lineterminator="\n")
        log.writeheader()
        log.writerows(rows)


def summarize(groups, columns, name):
    rows=[]
    for key,s in sorted(groups.items()):
        a,b,c=np.abs(np.array(s)).T
        rows.append(dict(**dict(zip(columns,key)),n=len(c),stock_over3=sum(a>3),signed_over3=sum(b>3),
                         pair_over3=sum(c>3),gain_v_stock=sum((a>3)&(c<=3)),loss_v_stock=sum((a<=3)&(c>3)),
                         gain_v_signed=sum((b>3)&(c<=3)),loss_v_signed=sum((b<=3)&(c>3)),
                         max_stock_dB=max(a),max_signed_dB=max(b),max_pair_dB=max(c)))
    write(name,rows)


def compare():
    data={k:np.load(OUT/f"fields_{k}.npz") for k in METHODS}
    signs={r["mesh"]+"_"+r["test"]:r["first_reflected"]=="True"
           for r in csv.DictReader((OUT/"cost_signed.csv").open())}
    rows=[]; phase=[]
    counts,depth=defaultdict(list),defaultdict(list)
    for case in CASES:
        t,az,el=fixture(case)
        for mode,mesh,ang,n in versions(case):
            key=case+"_"+mode
            level={k:db(d[key]) for k,d in data.items()}
            base={k:db(d[case+"_base"]) for k,d in data.items()}
            pair=data["pair"]
            if key+"_a" in pair:
                a,b=pair[key+"_a"],pair[key+"_b"]
                np.testing.assert_allclose(data["signed"][key],b if signs[key] else a,rtol=1e-12,atol=1e-14)
                angle=np.angle(b*np.conj(a),deg=True)
                loss=-20*np.log10(np.minimum(1.,abs(a+b)/(abs(a)+abs(b))))
                reference=20*np.log10(np.sqrt(4*np.pi)*(abs(a)+abs(b))*.5)
                for (i,j),v in np.ndenumerate(loss):
                    phase.append(dict(shape=case,test=mode,az_deg=az[i],el_deg=el,GHz=10,pol=("VV","HH")[j],
                                      first_dBsm=db(a[i,j]),second_dBsm=db(b[i,j]),phase_gap_deg=angle[i,j],
                                      mean_abs_dBsm=reference[i,j],coherent_dBsm=level["pair"][i,j],
                                      cancellation_dB=v))
            else:
                np.testing.assert_allclose(pair[key],data["signed"][key],rtol=1e-12,atol=1e-14)
            for (i,j),v in np.ndenumerate(level["pair"]):
                pol=("VV","HH")[j]
                row=dict(shape=case,test=mode,triangles=len(mesh),az_deg=az[i],el_deg=el,GHz=10,pol=pol)
                for k in METHODS:
                    a,b=base[k][i,j],level[k][i,j]
                    row.update({k+"_base_dBsm":a,k+"_test_dBsm":b,k+"_delta_dB":b-a,
                                k+"_depth_dB":max(base[k][:,j])-a})
                row.update(pair_minus_stock_dB=v-level["stock"][i,j],pair_minus_signed_dB=v-level["signed"][i,j])
                rows.append(row)
                if mode!="base":
                    values=[row[k+"_delta_dB"] for k in METHODS]
                    counts[case,mode,pol].append(values)
                    depth[case,mode,pol,int(row["stock_depth_dB"]//10)*10].append(values)
    write("levels.csv",rows)
    write("phase.csv",phase)
    columns=["shape","test","pol"]
    summarize(counts,columns,"summary.csv")
    summarize(depth,[*columns,"stock_depth_lower_dB"],"depth.csv")
    # Check the exact face-order control against its previous independent replay.
    old=list(csv.DictReader((OUT.parent/"order.csv").open()))
    for r in old:
        sample=next(x for x in rows if x["shape"]=="example" and x["test"]=="order" and
                    x["az_deg"]==float(r["az_deg"]) and x["pol"]==r["pol"])
        np.testing.assert_allclose(sample[r["method"]+"_delta_dB"],float(r["change_dB"]),atol=1e-8,rtol=0)
    return rows,phase


def chart(rows,phase):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(4,3,figsize=(12,8),layout="constrained",sharex="col")
    for j,(case,test,title) in enumerate([("example","order","Example · swap 0 and 26"),
                                            ("channel","order","Channel · shuffle"),
                                            ("channel","quarter","Channel · quarter faces")]):
        axes[0,j].set_title(title)
        for i,pol in [(0,"VV"),(2,"HH")]:
            cut=[r for r in rows if r["shape"]==case and r["test"]==test and r["pol"]==pol]
            x=[r["az_deg"] for r in cut]
            for key,color,marker,label in zip(METHODS,["#777777","#b34128","#00765f"],
                                               ["^","x","o"],["Stock","R9","Two frames"]):
                for idx,suffix in enumerate(["_test_dBsm","_delta_dB"]):
                    ax=axes[i+idx,j]
                    opts = dict(facecolors="none",edgecolors=color,s=48) if key=="pair" else dict(color=color,s=19)
                    ax.scatter(x,[r[key+suffix] for r in cut],marker=marker,label=label,**opts)
                    ax.grid(alpha=.15)
            axes[i,j].set_ylabel(pol+" (dBsm)")
            axes[i+1,j].set_ylabel("Change (dB)")
            axes[i+1,j].axhspan(-3,3,color="#e6efed",zorder=-2)
        axes[3,j].set_xlabel("Azimuth (degrees)")
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="outside upper center",ncol=3)
    fig.savefig(OUT/"levels.png",dpi=125)
    plt.close(fig)
    fig,axes=plt.subplots(2,2,figsize=(9,5),layout="constrained",sharex="col")
    for j,shape in enumerate(CASES[:2]):
        axes[0,j].set_title(shape.title()+" · original")
        for pol,color in [("VV","#ac4022"),("HH","#0a5779")]:
            cut=[r for r in phase if r["shape"]==shape and r["test"]=="base" and r["pol"]==pol]
            for i,y in enumerate(["phase_gap_deg","cancellation_dB"]):
                axes[i,j].scatter([r["az_deg"] for r in cut],[r[y] for r in cut],s=20,color=color,label=pol)
                axes[i,j].grid(alpha=.15)
        axes[1,j].set_xlabel("Azimuth (degrees)")
    axes[0,0].set_ylabel("Phase gap (degrees)")
    axes[1,0].set_ylabel("Cancellation (dB)")
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="outside upper center",ncol=2)
    fig.savefig(OUT/"phase.png",dpi=125)
    plt.close(fig)


if __name__=="__main__":
    chart(*compare())
