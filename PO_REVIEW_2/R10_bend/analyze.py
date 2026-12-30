"""Rebuild all per-look comparisons from complex arrays."""
from collections import defaultdict
from bend import HERE,AZ,FREQ,POLS,np,csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def data(path):
    with (HERE/path).open() as f:
        for r in csv.DictReader(f):
            amp=complex(float(r["re_m"]),float(r["im_m"]))
            yield ((int(r["GHz"]),int(r["az_deg"]),r["pol"]),(r["method"],int(r["n"])),
                   10*np.log10(4*np.pi*abs(amp)**2))


def write(path,rows):
    with (HERE/path).open("w") as handle:
        w=csv.DictWriter(handle,fieldnames=rows[0].keys(),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def levels():
    groups=defaultdict(dict)
    for path in ("reference.csv","reference10.csv","tab.csv"):
        for k,case,value in data(path):
            assert np.isfinite(value) and case not in groups[k]
            groups[k][case]=value
    assert len(groups)==len(AZ)*len(FREQ)*len(POLS)
    peak={f:max(v["EFIE",4 if f==10 else 3] for k,v in groups.items() if k[0]==f) for f in FREQ}
    rows=[]
    for (f,az,p),v in groups.items():
        n=4 if f==10 else 3
        assert len(v)==2*n+4
        ref=v["EFIE",n]
        movement=abs(v["EFIE",n-1]-ref)
        spread=np.ptp([v[form,order] for form in ("EFIE","CFIE") for order in (n-1,n)])
        for mode in ("one","auto"):
            value=v[mode,2]
            mesh=abs(value-v[mode,1])
            rows.append(dict(GHz=f,az_deg=az,el_deg=0,pol=p,
                            sector="mouth" if az<90 or az>270 else "side_back",mode=mode,
                            reference_n=n,EFIE_dBsm=ref,CFIE_dBsm=v["CFIE",n],PO_dBsm=value,error_dB=value-ref,
                            depth_dB=peak[f]-ref,EFIE_change_dB=movement,reference_span_dB=spread,
                            PO_change_dB=mesh,settled=int(spread<=.5),both_stable=int(max(spread,mesh)<=.5)))
    write("levels.csv",rows)
    return rows


def counts(rows):
    groups=defaultdict(list)
    for r in rows:
        band=min(int(r["depth_dB"]//10),4)
        depth=f"{band*10}-{band*10+10}" if band<4 else "40+"
        for f in (r["GHz"],"all"):
            for pol in ("both",r["pol"]):
                for d in ("all",depth):
                    groups[f,r["sector"],pol,r["mode"],d].append(r)
    output=[]
    for (f,sector,pol,mode,d),a in groups.items():
        row=dict(GHz=f,sector=sector,pol=pol,mode=mode,depth=d)
        for screen in ("all","settled","both_stable"):
            b=[abs(v["error_dB"]) for v in a if screen=="all" or v[screen]]
            row[screen]=len(b)
            row[screen+"_miss3"]=sum(z>3 for z in b)
        output.append(row)
    write("counts.csv",output)


def plot(rows,f):
    fig,axes=plt.subplots(2,2,sharex=True,figsize=(11,6.6),layout="constrained")
    for j,p in enumerate(POLS):
        ax,bx=axes[:,j]
        ax.set_title(p)
        for mode,label,color in [("one","One bounce","#c55d19"),("auto","Automatic","#155fa4")]:
            sector=sorted([r for r in rows if r["GHz"]==f and r["pol"]==p and r["mode"]==mode],
                         key=lambda v:v["az_deg"])
            def vals(key):
                return np.array([v[key] for v in sector])
            if mode=="one":
                ax.plot(AZ,vals("EFIE_dBsm"),color="#18252c",lw=2.3,label="EFIE")
                ax.plot(AZ,vals("CFIE_dBsm"),color="#3d986a",lw=1.4,ls="--",label="CFIE")
                bad=vals("settled")==0
                ax.scatter(AZ[bad],vals("EFIE_dBsm")[bad],color="#912c49",marker="x",s=24,
                           zorder=5,label="Unsettled reference")
            ax.plot(AZ,vals("PO_dBsm"),color=color,lw=1.3,label=label)
            bx.plot(AZ,vals("error_dB"),color=color,lw=1.3)
        bx.axhspan(-3,3,color="#dff1e5")
        bx.axhline(0,color="#36424d",lw=.7)
        bx.set_xlabel("Azimuth (degrees)")
        for a in (ax,bx):
            a.grid(alpha=.25)
            a.set_xticks(np.arange(0,361,60))
            a.set_xlim(0,360)
            for x in (90,270):
                a.axvline(x,color="#737373",lw=.75,ls="--")
    axes[0,0].set_ylabel("Level (dBsm)")
    axes[1,0].set_ylabel("PO minus EFIE (dB)")
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="outside lower center",ncol=5)
    fig.suptitle(f"Square duct with two turns  ·  {f} GHz  ·  elevation 0°")
    fig.savefig(HERE/f"bend_{f}.png",dpi=140)
    plt.close(fig)


if __name__=="__main__":
    rows=levels()
    counts(rows)
    for f in FREQ:
        plot(rows,f)
