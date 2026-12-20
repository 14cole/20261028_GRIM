"""Retrospective condition-probe experiments. No runtime thresholds change."""
from analyze import ROOT,conditions,read,save

def rows():
    for source,r in [('literal',z) for z in conditions()]+[('streams',z) for z in read(ROOT/'streams.csv')]:
        streamed=source=='streams'
        if streamed:
            gold=float(r['full'])
            estimates={k:float(r[str(k)]) for k in (2,4,8,16)}
        else:
            gold=r['exact']
            estimates={k:r['est'+str(k)] for k in (2,4,8,16)}
        reference=gold>1e6
        for rule,lo,k in [('width2',None,2),('width4',None,4),('width8',None,8),('width16',None,16),
                          ('near90',.90,8),('near95',.95,8),('near96',.96,8)]:
            t=estimates[2]
            check=lo is not None and 1.e6*lo<=t<=1.e6
            estimate=estimates[k] if lo is None else (max(t,estimates[k]) if check else t)
            price='' if streamed else (r['cpu'+str(k)] if lo is None else r['cpu2']+int(check)*r['cpu'+str(k)])
            yield dict(source=source,case=r['case'],channel=r.get('channel','VV'),stream=r.get('stream',''),
                       rule=rule,reference=gold,estimate=estimate,additional_check=int(check),
                       miss=int(estimate<=1e6 and reference),false_refusal=int(estimate>1e6 and not reference),
                       cpu_component_sum=price)
if __name__=='__main__':save(ROOT/'policy.csv',list(rows()))
