"""Independently score every returned array without using the original scoring code."""
from collections import defaultdict
import json
from pathlib import Path
import numpy as np
from study_paths import AUDITS, RECORDS, OUT

POLS=("TE","TM")
CASES=(("notch","3"),("notch","15"),("twin","4.4"),("twin","15"))

def read(path):
    with np.load(path) as z:
        for p in POLS:
            if z[p].shape != (180,) or not np.isfinite(z[p]).all() or not np.iscomplexobj(z[p]):
                raise ValueError(f"Invalid {p} field in {path}")
        return {p:z[p] for p in POLS}

def peakdiff(left,right):
    numerator=np.linalg.norm(left-right,ord=np.inf)
    return float(numerator / np.linalg.norm(right,ord=np.inf))

def errs(a,b):
    return {p:peakdiff(a[p],b[p]) for p in POLS}

def load_record(file):
    return json.loads(file.read_text())

def bounds(a):
    return [min(a),max(a)]

def build():
    jobs, pairs, independent, targets, checked = [],[],{},{},[]
    for name, frequency in CASES:
        case_name = name + "_" + frequency
        fields={}
        for meta in sorted((RECORDS / "jobs").glob(f"*_{case_name}_*.json")):
            m=load_record(meta)
            if m["published"]:
                fields[meta.stem]=read(meta.with_suffix(".npz"))
            elif meta.with_suffix(".npz").exists():
                raise ValueError(f"Refusal with fields {meta}")
            jobs.append(dict(job=meta.stem,case=case_name,published=m["published"],unknowns=m.get("unknowns"),
                             wall_s=m["wall_s"],peak_rss_mib=m["peak_rss_mib"],refusal=m.get("refusal")))
        prefix=f"nystrom_{case_name}_"
        ref=fields[prefix+"16_20"]
        for row in jobs:
            if row["case"]==case_name and row["published"]:
                row["error"]=errs(fields[row["job"]],ref)
        for old,new in [("6_6","8_8"),("8_8","8_12"),("8_12","12_16")]:
            change=errs(fields[prefix+old],fields[prefix+new])
            error=errs(fields[prefix+new],ref)
            for pol in POLS:
                pairs.append(dict(case=case_name,pair=old+"->"+new,pol=pol,change=change[pol],
                                  error_of_finer=error[pol],ratio=error[pol]/change[pol]))
        qualified=[row for row in jobs if row["case"]==case_name and row["job"].startswith(prefix) and
                   row.get("error") and row["job"]!=prefix+"16_20"]
        targets[case_name]={str(tol): next((x["job"] for x in sorted(qualified,key=lambda x:x["wall_s"])
                                            if max(x["error"].values()) <= tol),None) for tol in [1e-4,1e-5,1e-6,1e-7]}
        for gn,G in fields.items():
            if not gn.startswith("ghost_"):
                continue
            for nn,N in fields.items():
                if not nn.startswith(prefix) or nn==prefix+"16_20":
                    continue
                difference=max(*errs(G,N).values(),*errs(N,G).values())
                gerr=max(errs(G,ref).values())
                nerr=max(errs(N,ref).values())
                checked.append(dict(G=gn,N=nn,difference=difference,G_error=gerr,N_error=nerr,
                                    threshold_exists=difference < min(gerr,nerr)))
        if (name,frequency)==("notch","3"):
            with np.load(AUDITS/"precision-review/results/ref/notch.npz") as zz:
                independent[case_name]=errs({p:zz[f"ref_{p}"] for p in POLS},ref)
        if (name,frequency)==("twin","4.4"):
            with np.load(AUDITS/"controller-review/results/twin_fields.npz") as zz:
                independent[case_name]=errs({p:zz[f"ref_4.4_{p}"] for p in POLS},ref)
                n6=fields[prefix+"6_6"]
                cross={}
                for route in ["A1.0_4.4_20","B1.0_4.4_20"]:
                    G={p:zz[f"{route}_{p}"] for p in POLS}
                    cross[route]={"G_vs_N6":errs(G,n6),"G_vs_N16":errs(G,ref),"N6_vs_N16":errs(n6,ref)}
    diagnostics=defaultdict(dict)
    for record,keys,kind,identifier in [
        ("certificates",{"energy":"energy_defect_max","reciprocity":"reciprocity_defect"},"true_error",["fixture","pol"]),
        ("nystrom_pec",{"extinction":"extinction_max"},"true_error",["pol"]),
        ("trefftz",{"heldovererr":"residual_heldout"},"error",["pol"])]:
        data=load_record(RECORDS/f"{record}.json")
        for key,field in keys.items():
            ratios=defaultdict(list)
            for row in data:
                value=row[field]/row[kind] if record=="trefftz" else row[kind]/row[field]
                ratios["/".join(row[k] for k in identifier)].append(value)
                ratios["all"].append(value)
            diagnostics[record][key]={k:bounds(v) for k,v in ratios.items()}
    errors=load_record(RECORDS/"jobs_scored.json")
    archived={r["job"]:r for r in errors}
    emax=max(abs(x["error"][p]-archived[x["job"]]["error"][p]) for x in jobs if x["published"] for p in POLS)
    ratio_old={(r["case"],r["pair"],r["pol"]):r for r in load_record(RECORDS/"nystrom_pairs.json")}
    ratio_diffs={k:max(abs(r[k]-ratio_old[(r["case"],r["pair"],r["pol"])][k]) for r in pairs)
                 for k in ["change","error_of_finer","ratio"]}
    return {"jobs":jobs,"pairs":pairs,"cross_method":cross,"lower_frequency_reference_spread":independent,
            "first_non_reference_N_at_worst_channel_target":targets,"diagnostics":diagnostics,
            "archived_cross_combinations":checked,
            "verification":{"max_job_error_delta":emax,"max_pair_absolute_deltas":ratio_diffs}}

if __name__=="__main__":
    result=build()
    (OUT/"rescore.json").write_text(json.dumps(result,indent=2)+"\n")
    table=["# Four-case adjudication of Claude's exact files","",
           "Each case uses Claude's (16,20) Nyström result as reference here. All samples are complex. Timings and RSS are Claude's original Linux job measurements. An unavailable field is a recorded refusal.", "",
           "| Case | Job | Unknowns | Wall (s) | Peak (MiB) | TE error | TM error |",
           "|---|---|---:|---:|---:|---:|---:|"]
    for row in result['jobs']:
        e=row.get('error')
        vals=[row['case'],row['job'],str(row.get('unknowns') or '—'),f"{row['wall_s']:.2f}",f"{row['peak_rss_mib']:.1f}",
              f"{e['TE']:.5g}" if e else "refused",f"{e['TM']:.5g}" if e else "refused"]
        table.append("| " + " | ".join(vals) + " |")
    (OUT / 'JOB_TABLE.md').write_text("\n".join(table)+"\n")
    compact={k:v for k,v in result.items() if k not in ["jobs","pairs","archived_cross_combinations"]}
    print(json.dumps(compact,indent=2))
