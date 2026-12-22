"""Matched pair statistics. Each family receives the same weight."""
from statistics import median
def comparisons(clocks,pairs,families,primary):
    metrics=['wall','solve','cpu','rss','assembly','factor','operator_MiB','coefficients']
    per_case=[]
    aggregated=[]
    trend=[]
    for group in ['compressed','automatic']:
        rows=[r for r in pairs if r['group']==group]
        for k in sorted(set(r['case']for r in rows)):
            reps=[r for r in rows if r['case']==k]
            if len(reps)!=3:continue
            assert len({r['rep'] for r in reps})==3
            assert all(r['stock']==r['shared'] for r in reps)
            c=dict(group=group,case=k,family=families.get(k,'stress'),backend=reps[0]['stock'],n=reps[0]['n'],
                wins=sum(r['wall']<0 for r in reps),best=min(r['wall'] for r in reps),worst=max(r['wall'] for r in reps))
            for col in metrics:
                v=[r[col] for r in reps if r[col] is not None]
                if v:c[col]=median(v)
            per_case.append(c)
        p=[r for r in per_case if r['group']==group and r['case'] in primary]
        if len(p)<16:continue
        def family(part,metric):
            vals=[r[metric] for r in part if metric in r]
            return median(vals) if vals else None
        def across(part,metric):
            vals=[family([r for r in part if r['family']==f],metric) for f in sorted(set(r['family']for r in part))]
            vals=[v for v in vals if v is not None]
            return median(vals) if vals else None
        names=sorted(set(families.values()))
        for f in names:
            members=[r for r in p if r['family']==f]
            assert len(members)==2
            aggregated.append(dict(group=group,family=f,**{col:family(members,col)for col in metrics}))
        for variant,part in [('all',p),('holdouts',[r for r in p if r['case'] in primary[1::2]]),
                             ('no_foil',[r for r in p if r['case']!='foil'])]+[('without_'+f,[r for r in p if r['family']!=f]) for f in names]:
            q={r['case'] for r in part}
            old,new=[sum(r['wall'] for r in clocks if r['case'] in q and r['group']==group and r['arm']==a)for a in ['stock','shared']]
            trend.append(dict(group=group,selection=variant,**{col:across(part,col)for col in metrics},wins=sum(r['wins'] for r in part),
                    cases=len(q),faster=sum(r['wall']<0 for r in part),main_total=old,candidate_total=new,total_pct=(new/old-1)*100))
    return per_case,aggregated,trend
