"""Rescore Claude's frontier-review release records, without importing its scoring or table code."""
from pathlib import Path
import argparse, json
from collections import Counter
import numpy as np

POLS=("TE","TM")
CASES=[("rep3",5),("uniq3",5),("mix5",5),("near",5),("overlap",5),("cluster7",5),("cluster7",10)]
LADDER=[(8,12),(12,24),(16,48)]
def record(path):
    return json.loads(path.read_text())
def read(path,prefix=""):
    with np.load(path) as z:
        if "angles" in z:
            np.testing.assert_array_equal(z["angles"],np.arange(0.,360.,2.))
        out={p:z[prefix+p] for p in POLS}
        for f in out.values():assert f.shape==(180,) and np.iscomplexobj(f) and np.isfinite(f).all()
        return out
def delta(a,b):
    return {p:float(np.max(np.abs(a[p]-b[p]))/np.max(np.abs(b[p]))) for p in POLS}
def raw(dir,stem,prefix=""):
    return read(dir/(stem+".npz"),prefix)
def tree(dir,stem):
    return record(dir/(stem+".tree.json"))
def costs(runs):
    return {"wall_s":sum(x["wall_s"] for x in runs),"peak_MiB":max(x["tree_peak_mib"] for x in runs),"exit":[x["exit"] for x in runs]}
def report_outcome(e,spread,t):
    if not e:return "refused"
    if max(spread.values())>.2*t:return "undecided"
    if all(e[p]+spread[p]<=t for p in POLS):return "correct"
    if any(e[p]-spread[p]>t for p in POLS):return "wrong"
    return "undecided"
def max_pairs(fields):
    return {p:max(delta(x,y)[p] for j,x in enumerate(fields) for y in fields[:j]+fields[j+1:]) for p in POLS}
def analyze(survey,prior=None):
    R=survey/"results";d=R/"t2";cx=R/"t2cx"; all2={}; census={}; field_ident={};counter=Counter()
    for name,freq in CASES:
        case=f"{name}_{freq}";ref_full=f"mono_{case}_12_16"
        if not (d/(ref_full+".npz")).is_file():ref_full=f"mono_{case}_10_14"
        ref=raw(d,ref_full)
        sp=delta(raw(d,f"mono_{case}_8_12"),ref)
        c=dict(ref=ref_full,spread=sp,rows={});all2[case]=c; codex_runs=[]; codex_fields=[]; diagnostics=[]
        for L,s in LADDER:
            tag=f"{case}_l{L}_s{s}"; file=cx/(tag+".npz")
            codex_runs.append(tree(cx,tag));codex_fields.append(raw(cx,tag) if file.exists() else None)
            if file.exists():diagnostics.append(record(cx/(tag+".json")))
        census[case]=dict(codex_distinct_maps=[len(r["local_diagnostics"]) for r in diagnostics],
                          claude_distinct_maps=[])
        for target,ts in [(1e-3,"1e-3"),(1e-4,"1e-4")]:
            for method in ["ghost","tmap","group"]:
                key=f"{method}_{case}_{ts}";p=d/(key+".json")
                if not p.exists():continue
                j=record(p); arr=d/(key+".npz");pub=j["published"];lv=j.get("levels",[]);metrics=[]
                if lv:
                    F=[read(arr,f"L{i}_") for i in range(len(lv))]
                    metrics=[{"err":delta(x,ref),"change":delta(F[i-1],x) if i else None} for i,x in enumerate(F)]
                    ii=next((i for i,r in enumerate(metrics) if i and max(r["change"].values())<=target/2),None)
                    assert ii==j.get("published_level") and pub==(ii is not None)
                    if method=="tmap":census[case]["claude_distinct_maps"]=[w["distinct_maps"] for w in lv]
                e=delta(read(arr),ref) if pub else None
                cr=costs([tree(d,key)])
                row=dict(error=e,reported_level=j.get("published_level"),status=report_outcome(e,sp,target),per_level=metrics,**cr)
                c["rows"][f"{method}_{ts}"]=row
                if name!="overlap":counter[(method,ts,row["status"])]+=1
            indices=[i for i in range(1,len(LADDER)) if codex_fields[i] and codex_fields[i-1]]
            compare={i:dict(coarse_normalization=delta(codex_fields[i],codex_fields[i-1]),fine_normalization=delta(codex_fields[i-1],codex_fields[i])) for i in indices}
            levels={which:next((i for i in indices if max(compare[i][which].values())<=target/2),None) for which in ["coarse_normalization","fine_normalization"]}
            ii=levels["coarse_normalization"]
            c.setdefault("codex_ladder_comparison",compare)
            e=delta(codex_fields[ii],ref) if ii is not None else None
            pref=codex_runs[:ii+1] if ii is not None else codex_runs
            cr=costs(pref)
            c["rows"][f"codex_{ts}"]=dict(level=levels,status=report_outcome(e,sp,target),error=e,published_or_full_prefix=cr,reported_peak_alllevels=costs(codex_runs)["peak_MiB"])
            if name!="overlap":counter[("codex",ts,report_outcome(e,sp,target))]+=1
        # What part of tight-radius agreement is a shared numerical rule?
        if (d/f"tmap_{case}_1e-4.npz").exists():
            with np.load(d/f"tmap_{case}_1e-4.npz") as v:
                if "L2_TE" in v:
                    mono=raw(d,f"mono_{case}_8_12")
                    field_ident[case]=delta(read(d/f"tmap_{case}_1e-4.npz","L2_"),mono)
    held={};gridpairs=[];t1=R/"t1"; t1c=R/"t1c"
    for n in ["3","star","near"]:
        refs=[raw(t1,f"ref_{n}_{s}") for s in ("8_12","5_8","u160")]
        rows={}
        for target in ["standard","1e-3","1e-4"]:
            stem=f"auto_{n}_{target}"; j=record(t1/(stem+".json"));F=raw(t1,stem) if j.get("published") else None
            rows[target]={"err":delta(F,refs[0]) if F else None,**costs([tree(t1,stem)])}
        held[n]=dict(pairwise_reference_spread=max_pairs(refs),rows=rows)
    def gp(a,b):
        A,B=raw(t1,"grid_3_"+a),raw(t1,"grid_3_"+b);R0=raw(t1,"ref_3_8_12")
        gridpairs.append(dict(start=a,end=b,change=delta(A,B),error=delta(B,R0)))
    for h in (5,8):
        for a,b in zip([0,4,8],[4,8,12]):gp(f"{h}_{a}_1_1",f"{h}_{b}_1_1")
    for l in [0,4,8,12]:gp(f"5_{l}_1_1",f"8_{l}_1_1")
    for a,b in [(1,2),(2,4)]:
        gp(f"5_8_{a}_{a}",f"5_8_{b}_{b}");gp(f"5_8_{a}_1",f"5_8_{b}_1")
    ctrl={}
    for n in ["star","near","gap01","gap002","twin"]:
        need=[n+"_coarse",n+"_fine"];a,b=[raw(t1c,k) for k in need]
        if n.startswith("gap"):ref=raw(t1c,n+"_ref_b")
        elif n=="twin":ref=raw(R/"cxref","twin5_12_16")
        else:ref=raw(t1,"ref_"+n+"_8_12")
        ch,e=delta(a,b),delta(b,ref)
        ctrl[n]=dict(change=ch,fine_error=e,coarse_error=delta(a,ref),**costs([tree(t1c,k) for k in need]))
    corners={}; rawcx=R/"t1cx/raw"
    for f in sorted(rawcx.glob("*.npz")):
        j=record(f.with_suffix(".json")); w=299792458*np.sqrt(2)/(.08)*1e-9
        nm="twin5" if j["case"]=="twin" else "square_"+min(["0","0.0001","0.01"],key=lambda x:abs(float(x)-(j["ghz"]/w-1)))
        rr=raw(R/"cxref",nm+"_12_16");a=read(f)
        corners[f.stem]=dict(error=delta(a,rr),case=nm)
        if prior and (prior/"localcorner/results"/f.name).exists():
            corners[f.stem]["archive_change"]=delta(a,read(prior/"localcorner/results"/f.name))
    return dict(separated=all2,distinct_maps=census,level2_maps_vs_same_nystrom=field_ident,counts_excluding_overlap={" ".join(k):v for k,v in counter.items()},held=held,gridpairs=gridpairs,controller=ctrl,corner_replay=corners)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("survey",type=Path);p.add_argument("--prior",type=Path);p.add_argument("--out",type=Path,default=Path(__file__).parent/"results/recomputed.json");a=p.parse_args()
    val=analyze(a.survey.resolve(),a.prior);a.out.write_text(json.dumps(val,indent=2)+"\n")
    print(val["counts_excluding_overlap"],len(val["corner_replay"]),val["controller"]["twin"]);print(val["distinct_maps"])
