"""Produce R10 level and convergence tables without rerunning the solvers."""
from collections import defaultdict
import csv

from reference import AZ, FREQ, SHAPES, HERE, POLS, np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CAPS = (1,2,3,4,5,8,10,12,16,20,25,32,40,50)


def read(path):
    with (HERE/path).open() as handle:
        yield from csv.DictReader(handle)


def write(path, rows):
    with (HERE/path).open("w") as handle:
        writer=csv.DictWriter(handle,fieldnames=rows[0].keys(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def level(z):
    return 10*np.log10(4*np.pi*np.abs(z)**2)


def series():
    ref,po=defaultdict(dict),defaultdict(lambda:np.full((2,50),np.nan+0j))
    def key(r):
        return r["shape"],int(r["GHz"]),int(r["az_deg"]),r["pol"]
    for r in read("reference.csv"):
        ref[key(r)][int(r["ppw"])]=complex(float(r["re_m"]),float(r["im_m"]))
    for r in read("rays.csv"):
        po[key(r)][int(r["sides"])//40-1,int(r["cap"])-1]=complex(float(r["re_m"]),float(r["im_m"]))
    assert set(ref)==set(po) and len(ref)==len(SHAPES)*len(FREQ)*len(AZ)*len(POLS)
    peak=defaultdict(lambda:-np.inf)
    for (shape,f,az,pol),z in ref.items():
        peak[shape,f]=max(peak[shape,f],level(z[28]))
    rows=[]
    for k,z in ref.items():
        shape,f,az,pol=k
        direct=level(z[28])
        uncertainty=abs(direct-level(z[14]))
        coarse,fine=level(po[k])
        assert np.isfinite(coarse).all() and np.isfinite(fine).all()
        depth=peak[shape,f]-direct
        stable_order=np.flatnonzero(np.maximum.accumulate(abs(fine-fine[-1])[::-1])[::-1]<=.5)[0]+1
        for cap in CAPS:
            pred=fine[cap-1]
            mesh=abs(pred-coarse[cap-1])
            rows.append(dict(shape=shape,GHz=f,az_deg=az,el_deg=0,pol=pol,cap=cap,
                             sector="mouth" if az<90 else "side_back",reference_dBsm=direct,
                             PO_dBsm=pred,error_dB=pred-direct,depth_dB=depth,
                             ref_change_dB=uncertainty,mesh_change_dB=mesh,
                             ref_stable=int(uncertainty<=.5),both_stable=int(max(uncertainty,mesh)<=.5),
                             vs_auto_dB=pred-fine[-1],minimum_persistent_cap=stable_order,
                             abs_complex_error_m=abs(z[28]-po[k][1,cap-1])))
    write("levels.csv",rows)
    return rows


def summary(rows, name, fields, depth=False):
    groups=defaultdict(list)
    for r in rows:
        key=tuple(r[c] for c in fields)
        if depth:
            d=min(int(r["depth_dB"]//10),4)
            key+=(f"{d*10}-{d*10+10}" if d<4 else "40+",)
        groups[key].append(r)
    data=[]
    for key, group in groups.items():
        stats=dict(zip(fields+(["depth_dB"] if depth else []),key))
        def arr(field):
            return np.asarray([x[field] for x in group])
        errors=abs(arr("error_dB"))
        orders=arr("minimum_persistent_cap")
        stats.update(samples=len(group),miss3=int((errors>3).sum()),worst_abs_dB=errors.max(),
                     differs_from_auto_over_half=int((abs(arr("vs_auto_dB"))>.5).sum()),
                     persistent_half_dB=int((orders<=arr("cap")).sum()),
                     mesh_over_half=int((arr("mesh_change_dB")>.5).sum()))
        for screen in ("ref_stable","both_stable"):
            good=arr(screen)>0
            stats[screen]=int(good.sum())
            stats[screen+"_miss3"]=int((errors[good]>3).sum())
        data.append(stats)
    write(name,data)


def transitions(rows):
    tests=defaultdict(dict)
    for r in rows:
        tests[r["shape"],r["GHz"],r["pol"],r["az_deg"],r["sector"]][r["cap"]]=r
    groups=defaultdict(list)
    for (shape,f,pol,az,sector),v in tests.items():
        for cap in CAPS[1:]:
            for screen,keep in [("all",True),("ref_stable",v[cap]["ref_stable"]),
                                ("common_stable",v[cap]["both_stable"] and v[1]["both_stable"])]:
                if keep:
                    for freq in (f,"all"):
                        groups[shape,freq,pol,sector,cap,screen].append([abs(v[c]["error_dB"]) for c in (1,cap)])
    data=[]
    for (shape,f,pol,sector,cap,screen),values in groups.items():
        base,trial=np.asarray(values).T
        fixed=int(((base>3)&(trial<=3)).sum())
        lost=int(((base<=3)&(trial>3)).sum())
        data.append(dict(shape=shape,GHz=f,pol=pol,sector=sector,cap=cap,screen=screen,
                         samples=len(values),miss_one=int((base>3).sum()),miss_cap=int((trial>3).sum()),
                         fixed=fixed,lost=lost,net=fixed-lost,
                         increased_abs_error=int((trial>base+1e-10).sum())))
    write("transitions.csv",data)


def box_check(rows):
    key=lambda r:(r["shape"],int(r["GHz"]),int(r["az_deg"]),r["pol"])
    tab={key(r):r for r in read("tab.csv")}
    output=[]
    for r in rows:
        if r["cap"]!=50:
            continue
        v=tab[key(r)]
        box=level(complex(float(v["box_re_m"]),float(v["box_im_m"])))
        output.append({**{k:r[k] for k in ("shape","GHz","az_deg","el_deg","pol","sector",
                       "reference_dBsm","depth_dB","ref_change_dB","ref_stable")},
                       "automatic_dBsm":r["PO_dBsm"],"box_dBsm":box,
                       "error_dB":box-r["reference_dBsm"]})
    assert len(output)==len(tab)
    write("box_levels.csv",output)
    return {key(r):r for r in output}


def plot(rows,name,f,box):
    fig,axes=plt.subplots(2,2,figsize=(11,6.4),sharex=True,layout="constrained")
    for col,pol in enumerate(POLS):
        ax,bx=axes[:,col]
        ax.set_title(pol)
        for cap,color,label in [(1,"#646079","One"),(5,"#ab4217","Five"),(50,"#007383","Automatic")]:
            a=sorted([r for r in rows if r["shape"]==name and r["GHz"]==f and
                      r["pol"]==pol and r["cap"]==cap],key=lambda r:r["az_deg"])
            def vals(key):
                return np.asarray([r[key] for r in a])
            if cap==1:
                ax.plot(AZ,vals("reference_dBsm"),lw=2.4,color="#162933",label="Direct GHOST")
                checked=np.array([box[name,f,az,pol]["box_dBsm"] for az in AZ])
                ax.plot(AZ,checked,lw=1.2,color="#bd74c3",ls="--",label="GHOST option, one")
                bx.plot(AZ,checked-vals("reference_dBsm"),lw=1.2,color="#bd74c3",ls="--")
            ax.plot(AZ,vals("PO_dBsm"),lw=1.4,color=color,label=label)
            bx.plot(AZ,vals("error_dB"),lw=1.4,color=color)
            bad=vals("ref_stable")==0
            bx.scatter(AZ[bad],vals("error_dB")[bad],marker="x",s=32,color=color)
        bx.axhspan(-3,3,color="#e0f0e6",zorder=-2)
        bx.axhline(0,color="#38494e",lw=.7)
        bx.set_xlabel("Azimuth (degrees)")
        for panel in (ax,bx):
            panel.set_xticks(np.arange(0,181,30))
            panel.axvline(90,color="#777777",lw=.8,ls="--")
            panel.grid(alpha=.25,lw=.5)
    axes[0,0].set_ylabel("Level (dBsm)")
    axes[1,0].set_ylabel("PO minus GHOST (dB)")
    fig.suptitle(f"{name.capitalize()}  ·  {f} GHz  ·  elevation 0°  ·  opening at 0°")
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc="outside lower center",ncol=5)
    fig.savefig(HERE/f"{name}_{f}.png",dpi=135)
    plt.close(fig)


def bounce_curve(rows):
    # One copy per sample, with all caps taken from the original complex sweep.
    mouth=[r for r in rows if r["sector"]=="mouth" and r["cap"]==50]
    columns=defaultdict(dict)
    for v in read("rays.csv"):
        if v["sides"]=="80" and int(v["az_deg"])<90:
            k=v["shape"],int(v["GHz"]),int(v["az_deg"]),v["pol"]
            columns[k][int(v["cap"])]=level(complex(float(v["re_m"]),float(v["im_m"])))
    fig,axs=plt.subplots(1,2,figsize=(11,4.5),sharex=True,sharey=True,layout="constrained")
    data=[]
    for j,shape in enumerate(SHAPES):
        selected=[r for r in mouth if r["shape"]==shape]
        aps=[]
        for cap in range(1,51):
            changes=[r["minimum_persistent_cap"]>cap for r in selected]
            errors=[abs(columns[shape,r["GHz"],r["az_deg"],r["pol"]][cap]-r["reference_dBsm"])>3
                    for r in selected]
            data.append(dict(shape=shape,cap=cap,samples=len(errors),
                             unstable=sum(changes),miss3=sum(errors)))
            aps.append([sum(changes),sum(errors)])
        ax=axs[j]
        for i,(color,label) in enumerate([("#396994","Not settled within 0.5 dB of Automatic"),
                                          ("#b14422","More than 3 dB from direct GHOST")]):
            ax.plot(range(1,51),np.array(aps)[:,i],lw=1.8,color=color,label=label)
        ax.set_title(f"{shape.capitalize()}  ·  {len(selected)} samples")
        ax.set_xticks([1,5,10,20,30,40,50])
        ax.set_xlabel("Bounce limit")
        ax.set_ylim(0,len(selected))
        ax.grid(alpha=.25)
    axs[0].set_ylabel("Samples")
    fig.legend(*axs[0].get_legend_handles_labels(),loc="outside lower center",ncol=2)
    fig.suptitle("Ray convergence and agreement with GHOST  ·  mouth sector")
    fig.savefig(HERE/"orders.png",dpi=145)
    plt.close(fig)
    write("orders.csv",data)


def main():
    rows=series()
    summary(rows,"by_cap.csv",["shape","GHz","pol","sector","cap"])
    summary(rows,"by_frequency.csv",["GHz","sector","cap"])
    summary(rows,"by_depth.csv",["sector","cap","pol"],True)
    summary(rows,"totals.csv",["sector","cap"])
    transitions(rows)
    bounce_curve(rows)
    box=box_check(rows)
    for name in SHAPES:
        for f in FREQ:
            plot(rows,name,f,box)


if __name__=="__main__":
    main()
