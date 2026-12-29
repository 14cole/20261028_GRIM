"""Read saved T1–T4 synthetic experiments. No GRIM source or input edits."""
from pathlib import Path
import csv
import gzip

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

C = 299792458.
OUT = Path(__file__).parent
BASE = OUT.parent
INK, GREEN, RED, GREY, BLUE = "#16344A", "#03735F", "#AD3D1A", "#DDE5EA", "#1C66AF"
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,
                     "text.color":INK,"axes.labelcolor":INK,"axes.edgecolor":"#91A3B1",
                     "xtick.color":INK,"ytick.color":INK,"axes.titleweight":"bold",
                     "axes.titlelocation":"left","figure.dpi":125})


def save(name, records):
    with (OUT/(name+".csv")).open("w",newline="") as f:
        w = csv.DictWriter(f,records[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    plt.savefig(OUT/(name+".png"),dpi=132)
    plt.close()


def panel(tag):
    with (BASE/"t2"/"samples.csv").open() as h:
        data = [row for row in csv.DictReader(h) if row["pol"]==tag]
    def get(key):
        return np.array([float(row[key]) for row in data]).reshape(61,21)
    return get


def amp(level):
    return 10**(level/20)


def level(field):
    return 20*np.log10(abs(field))


def drift():
    """Observe D and clean level only. If actual D* satisfies |D*-D| ≤ B,
    then 1-B/|D| ≤ |D*|/|D| ≤ 1+B/|D| by triangle inequalities.
    1-10^(-3/20) is more restrictive than 10^(3/20)-1.
    """
    fig, axes = plt.subplots(1,2,figsize=(10.2,3.9),layout="constrained")
    fig.suptitle("Largest reference shift consistent with a ±3 dB bound",fontsize=15,weight="bold")
    records=[]
    drift_map=[]
    for ax,pol in zip(axes,("HH","VV")):
        get = panel(pol)
        az, freq = get("az_deg"),get("f_GHz")
        clean = amp(get("clean_dBsm"))
        # Reconstruct the observed trace from the archived T2 level and error.
        observed = amp(get("delta_dBsm")+get("shifted1mm_dB_error"))
        phase_per_mm = 2*np.pi*freq*1e6/C*np.cos(np.radians(az))
        ratio = (1-amp(-3))*observed/(2*clean)
        limit = np.where(ratio>=1,np.inf,np.arcsin(np.minimum(ratio,1))/phase_per_mm)
        # Verify against T2's independent aligned run only after the prediction.
        ok = get("scored") > 0
        err = abs(get("shifted1mm_dB_error"))
        certified=ok & (limit>=1)
        assert np.all(err[certified]<=3)
        at = (30,10)
        records.append(dict(pol=pol,scored=ok.sum(),passed=certified.sum(),
                            wrongly_passed=np.sum(certified & (err>3)),
                            good_withheld=np.sum(ok & ~certified & (err<=3)),
                            true_misses=np.sum(ok & (err>3)),center_limit_mm=limit[at],
                            center_error_db=get("shifted1mm_dB_error")[at]))
        for j in np.ndindex(az.shape):
            drift_map.append(dict(pol=pol,az_deg=az[j],f_ghz=freq[j],limit_mm=limit[j],
                                  observed_dbsm=level(observed[j]),clean_dbsm=level(clean[j])))
        # Show all acquired samples. Truth-based T2 scoring only affects CSV totals.
        vals=np.digitize(limit,[.25,.5,1.,2.])
        im=ax.pcolormesh(az[:,0],freq[0],vals.T,shading="nearest",vmin=-.5,vmax=4.5,
                         cmap=ListedColormap([RED,"#DE8040","#F4C887","#74BDA5",GREEN]))
        ax.plot(0,1.2,"o",ms=7,mfc="none",mec="white",mew=2)
        ax.set_title(f"{pol}    0° at 1.2 GHz   {limit[at]:.2f} mm",fontsize=11)
        ax.set_xlabel("Azimuth (degrees)")
        ax.set_ylabel("GHz")
    bar=fig.colorbar(im,ax=axes,orientation="horizontal",ticks=range(5),aspect=45,pad=.05)
    bar.ax.set_xticklabels(["<0.25 mm","0.25–0.5","0.5–1","1–2","≥2 mm"])
    with (OUT/"drift_map.csv").open("w",newline="") as h:
        w=csv.DictWriter(h,drift_map[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(drift_map)
    save("drift",records)


def conflict():
    """A common level within 3 dB of all estimates exists iff their span ≤6 dB."""
    fields=np.load(BASE/"t1"/"samples.npz")
    fig,axes=plt.subplots(1,2,figsize=(10.6,4),layout="constrained")
    fig.suptitle("Can all three estimates be within ±3 dB of one level?",fontsize=15,weight="bold")
    records=[]
    for name in ("isolated","ring40","point10","point30","shadow0.01","drift0.1","miss0.05"):
        az=fields[name+"_az_deg"]
        f=fields[name+"_f_Hz"]
        estimates=np.stack([level(fields[name+"_"+key]) for key in ("cut","model","subtract")])
        span=np.ptp(estimates,axis=0)
        fail=span>6+1e-9
        ok=fields[name+"_scored"]
        wrong=abs(estimates[0]-level(fields[name+"_truth"]))>3
        records.append(dict(case=name,n=ok.sum(),conflict=np.sum(ok&fail),
                            cut_miss=np.sum(ok&wrong),cut_miss_no_conflict=np.sum(ok&wrong&~fail),
                            good_cut_conflict=np.sum(ok&~wrong&fail)))
        if name not in ("point30","shadow0.01"):
            continue
        ix=np.argmin(abs(f-1e10))
        ax=axes[0 if name=="point30" else 1]
        ax.axhline(6,color=RED,lw=1.5,ls="--",label="6 dB limit")
        ax.plot(az,span[:,ix],color=INK,lw=1.5,marker="o",ms=3,label="Method spread")
        ax.set_xlim(-12,12)
        ax.set_ylim(0,1.26*np.max(span[abs(az)<=12,ix]))
        ax.set_title("Strong point    +30 dB" if name=="point30" else "Parallel line    0.01 in behind",fontsize=11)
        ax.set_ylabel("Highest minus lowest (dB)")
        ax.set_xlabel("Azimuth (degrees) at 10 GHz")
        ax.legend(loc="upper center",ncol=2,frameon=False,fontsize=9)
    save("conflict",records)


def lag():
    """Select one rigid shift on the training arc. Grade on a separate arc."""
    pairs={key:[] for key in ("turn","turn_gain5","opposite","different")}
    with gzip.open(BASE/"t3"/"looks.csv.gz","rt") as f:
        for row in csv.DictReader(f):
            if row["case"] in pairs:
                pairs[row["case"]].append([float(row[k]) for k in ("az_deg","reference_dbsm","candidate_dbsm")])
    fig,axes=plt.subplots(1,2,figsize=(10.5,4),layout="constrained")
    fig.suptitle("Would one angle correction also work on a new sector?",weight="bold",fontsize=15)
    labels=["Turn","Turn and +5 dB","Opposite turns","Different body"]
    records=[]
    for name,label,color in zip(pairs,labels,(GREEN,RED,BLUE,INK)):
        az,a,b=np.array(pairs[name]).T
        train,hold=az<90,(az>=91)&(az<179)
        steps=np.arange(-12,13)
        r=np.array([np.corrcoef(amp(a[train])**2,amp(np.roll(b,-i)[train])**2)[0,1] for i in steps])
        best=steps[r.argmax()]
        before=b[hold]-a[hold]
        after=np.roll(b,-best)[hold]-a[hold]
        records.append(dict(case=name,shift_deg=.025*best,train_correlation=r.max(),
                            held_out_raw_pct=np.mean(abs(before)<=3)*100,
                            held_out_corrected_pct=np.mean(abs(after)<=3)*100,
                            held_out_median_db=np.median(after)))
        if name=="turn_gain5":
            axes[1].plot(az[hold],before,color=INK,lw=1,label="Original")
            axes[1].plot(az[hold],after,color=RED,lw=2,label="Corrected")
    y = np.arange(len(labels))
    axes[0].barh(y-.18,[r["held_out_raw_pct"] for r in records],.36,color=INK,label="Original")
    axes[0].barh(y+.18,[r["held_out_corrected_pct"] for r in records],.36,color=RED,label="Corrected")
    axes[0].set_yticks(y,labels)
    axes[0].invert_yaxis()
    axes[0].set(xlabel="Within ±3 dB (%)",xlim=(0,100))
    axes[0].set_title("Test arc    91° to 179°")
    axes[1].axhspan(-3,3,color="#DCF2E9",zorder=-5)
    axes[1].set(xlim=(91,96),xlabel="Azimuth (degrees)",ylabel="Signed difference (dB)")
    axes[1].set_title("Turn and +5 dB    91° to 96° detail")
    fig.legend(*axes[0].get_legend_handles_labels(),loc="outside lower center",ncol=2,frameon=False)
    save("lag",records)


def sampling():
    """Compare old samples to acquired midpoints, never infer a missed peak
    by interpolation. An extra quarter-cycle pass challenges the midpoint test.
    """
    # T4 opposing scatterers 10 m apart. Period in MHz.
    width=C/(2*10)*1e-6
    fig,axes=plt.subplots(1,2,figsize=(10.7,4),layout="constrained")
    fig.suptitle("Can a second pass still miss the peak?",weight="bold",fontsize=15)
    records=[]
    for ax,q in zip(axes,(1,2)):
        x = np.arange(33)*q/4
        # Independent power identity for amplitudes 1 and -0.9.
        p = 1.81-1.8*np.cos(2*np.pi*x)
        y = 10*np.log10(p)
        masks=[np.arange(len(x))%4==0,np.arange(len(x))%4==2,np.arange(len(x))%2==1]
        peaks=[max(y[m]) for m in masks]
        records.append(dict(q=q,step_MHz=q*width,first_peak_db=peaks[0],second_peak_db=peaks[1],
                            quarter_peak_db=peaks[2],true_peak_db=20*np.log10(1.9)))
        for mask,color,marker in zip(masks,(INK,RED,GREEN),("o","D","^")):
            ax.scatter(x[mask]*width,y[mask],s=38,color=color,marker=marker)
        ax.set_title(f"Step    {q*width:.2f} MHz",fontsize=12)
        ax.set(xlim=(-2,width*4+2),ylim=(-23,9),xlabel="Frequency above 10 GHz (MHz)",ylabel="Level (dBsm)")
        ax.axhline(20*np.log10(1.9),color="#889BA5",ls="--",lw=1,zorder=-1)
    fig.legend(axes[0].collections,["Original","Midpoints","Quarter offsets"],
               loc="outside lower center",ncol=3,frameon=False)
    save("sampling",records)


if __name__=="__main__":
    drift()
    conflict()
    lag()
    sampling()
