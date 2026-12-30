"""Score the physical reference screen separately from the discrete identity."""
from controls import BASE,EL,AZ,POLS,CONTROLS,FREQ,MESH,np,csv,put
from collections import defaultdict


def db(z):
    return 10*np.log10(4*np.pi*abs(z)**2)


def inputs():
    fields=defaultdict(lambda:np.full((len(AZ),len(EL),len(POLS)),np.nan+0j))
    with (BASE/"fields.csv").open() as h:
        for r in csv.DictReader(h):
            key=r["shape"],int(r["GHz"]),int(r["n"]),r["form"]
            pos=(list(AZ).index(int(r["az_deg"])),list(EL).index(float(r["el_deg"])),POLS.index(r["pol"]))
            assert not np.isfinite(fields[key][pos])
            fields[key][pos]=complex(float(r["re_m"]),float(r["im_m"]))
    assert len(fields)==len(MESH)*len(FREQ)*len(CONTROLS)*2
    assert all(np.isfinite(a).all() for a in fields.values())
    return fields


def label(shape,n,f,method):
    return f"{shape}_{n}_{f}_{method}"


def reference(t,name,f):
    first=db(t[name,f,2,"EFIE"])
    final=db(t[name,f,3,"EFIE"])
    aux=db(t[name,f,3,"CFIE"])
    spread=np.ptp([db(t[name,f,n,method]) for n in (2,3) for method in ("EFIE","CFIE")],axis=0)
    return final,abs(final-first),aux,spread


def evaluate():
    t=inputs()
    modal=np.load(BASE/"modal_fields.npz")
    all_rows=[]
    checks=[]
    for shape,(order,*_) in CONTROLS.items():
        for n in MESH:
            for f in FREQ:
                ref=t[shape,f,n,"EFIE"]
                solution=modal[label(shape,n,f,"corrected_"+str(order//2))]
                err=abs(db(solution)-db(ref))
                checks.append(dict(shape=shape,n=n,GHz=f,max_absolute_field_m=abs(solution-ref).max(),
                                   max_abs_dB=err.max(),over_half=int((err>.5).sum())))
    put("identity.csv",checks)
    po=np.load(BASE/"po_fields.npz")
    bench=np.load(BASE/"dense_timing_fields.npz")
    for name,(order,*_) in CONTROLS.items():
        np.testing.assert_allclose(bench[name],t[name,3,3,"EFIE"],atol=1e-10,rtol=1e-9)
        for fi,f in enumerate(FREQ):
            ref,change,other,spread=reference(t,name,f)
            for method in ["PO","restricted"]+[f"corrected_{j}" for j in range(2,order//2+1)]:
                if method=="PO":
                    z=po[name][:,:,fi,:]
                    previous=None
                else:
                    z=modal[label(name,3,f,method)]
                    previous=modal[label(name,2,f,method)]
                current=db(z)
                final=method==f"corrected_{order//2}"
                for i,j,p in np.ndindex(ref.shape):
                    idx=i,j,p
                    stable=spread[idx]<=.5
                    movement=None if previous is None else abs(db(previous[idx])-current[idx])
                    all_rows.append(dict(shape=name,GHz=f,az_deg=AZ[i],el_deg=EL[j],pol=POLS[p],
                           method="full" if final else method,ref_dBsm=ref[idx],CFIE_dBsm=other[idx],
                           result_dBsm=current[idx],error_dB=current[idx]-ref[idx],depth_dB=ref.max()-ref[idx],
                           ref_move_dB=change[idx],ref_span_dB=spread[idx],settled=int(stable),
                           trial_move_dB=movement,abs_error_m=abs(z[idx]-t[name,f,3,"EFIE"][idx])))
    put("levels.csv",all_rows)
    return all_rows


def summary(rows):
    groups=defaultdict(list)
    bins=defaultdict(list)
    pairs=defaultdict(dict)
    for r in rows:
        for f in (r["GHz"],"all"):
            for p in (r["pol"],"both"):
                groups[r["shape"],f,p,r["method"]].append(r)
        band=min(int(r["depth_dB"]//10),4)
        bins[r["shape"],r["pol"],r["method"],f"{band*10}-{band*10+10}" if band<4 else "40+"].append(r)
        if r["settled"]:
            pairs[r["shape"],r["GHz"],r["az_deg"],r["el_deg"],r["pol"]][r["method"]]=abs(r["error_dB"])
    def score(group):
        result={}
        for screen in ("all","settled"):
            err=np.array([abs(r["error_dB"]) for r in group if screen=="all" or r["settled"]])
            result[screen]=len(err)
            result[screen+"_miss05"]=int((err>.5).sum())
            result[screen+"_miss3"]=int((err>3).sum())
            result[screen+"_max_abs_dB"]=err.max() if len(err) else None
        result["trial_move_over_half"]=sum(r["trial_move_dB"] is not None and r["trial_move_dB"]>.5
                                                for r in group) if group[0]["trial_move_dB"] is not None else None
        return result
    put("summary.csv",[dict(shape=shape,GHz=f,pol=p,method=m,**score(v))
                       for (shape,f,p,m),v in groups.items()])
    put("depth.csv",[dict(shape=shape,pol=p,method=m,depth=band,**score(v))
                     for (shape,p,m,band),v in bins.items()])
    gains=defaultdict(list)
    for key,cases in pairs.items():
        for method,value in cases.items():
            if method!="PO":
                gains[key[0],method].append([cases["PO"],value])
    result=[]
    for (shape,method),v in gains.items():
        base,trial=np.array(v).T
        fixed=int(((base>3)&(trial<=3)).sum())
        lost=int(((base<=3)&(trial>3)).sum())
        result.append(dict(shape=shape,method=method,settled=len(base),fixed=fixed,lost=lost,
                           net=fixed-lost,worse_abs=int((trial>base+1e-9).sum())))
    put("gains.csv",result)


if __name__=="__main__":
    summary(evaluate())
