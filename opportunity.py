"""Retrospective scheduling opportunity, including family-held-out scalar cutoffs."""
import sys
from score import *

def study(rows):
    validate(rows)
    options=('auto','2','4')
    tasks=[]
    for key in FIRST+SECOND:
        g=[r for r in rows if r['case']==key]
        cost={r['cost'] for r in g if r['arm']=='auto'}
        require(len(cost)==1 and 0<next(iter(cost))<8.,'cost changed')
        item={'name':key,'cost':next(iter(cost)),'family':next(f for f in FAMILY if key in FAMILY[f])}
        for arm in options:
            z=[r for r in g if r['arm']==arm]
            require(all(r['width']==(1 if arm=='auto' else int(arm)) for r in z),'unsupported planner')
            item[arm]={k:median(t[k] for t in z) for k in ('wall','cold','first','rss','pss','private')}
            item[arm]['replays']=sum(deferred(r)+sum(p['failed'] for p in r['points']) for r in z)
            item[arm]['operators']=median(sum(p['stages']['operators'] for p in r['points']) for r in z)
        tasks.append(item)
    def sumup(rule):
        summary={}
        for k in ('wall','cold','rss','first','pss','private'):
            paired=[(t['auto'][k],t[rule(t)][k]) for t in tasks]
            ratios=[100*(b/a-1) for a,b in paired]
            summary[k]=dict(median=median(ratios),worst=max(ratios))
            if k in ('wall','cold'):
                summary[k].update(total_base=sum(a for a,b in paired),total_test=sum(b for a,b in paired),
                        ratio_pct=100*(sum(b for a,b in paired)/sum(a for a,b in paired)-1))
        summary['chosen']={t['name']:rule(t) for t in tasks}
        summary['retry_count']=sum(t[rule(t)]['replays'] for t in tasks)
        return summary
    def scalar(train,arm):
        # Every partition of observed costs. Prefer serial, then the highest threshold on ties.
        choices=[8.]+sorted({t['cost'] for t in train},reverse=True)
        return min(choices,key=lambda x:sum(t[arm if t['cost']>=x else 'auto']['wall'] for t in train))
    out={'best_observed':sumup(lambda t:min(options,key=lambda a:t[a]['wall'])),
         'lowest_median_rss':sumup(lambda t:min(options,key=lambda a:t[a]['rss'])),
         'costs':{t['name']:t['cost'] for t in tasks},
         'auto_operators':{t['name']:t['auto']['operators'] for t in tasks}}
    for arm in ('2','4'):
        cutoff=scalar(tasks,arm)
        holdout={f:scalar([t for t in tasks if t['family']!=f],arm) for f in FAMILY}
        out[arm]={'cutoff':cutoff,'leave_one_out':holdout,
                  'optimistic':sumup(lambda t:arm if t['cost']>=cutoff else 'auto'),
                  'held_out':sumup(lambda t:arm if t['cost']>=holdout[t['family']] else 'auto')}
    return out

if __name__=='__main__':
    text=json.dumps(study(read('all.gz')+read('extra.gz')),indent=2,allow_nan=False)+'\n'
    if sys.argv[1:]==['--write']:
        with open('opportunity.json','x') as fh:fh.write(text)
    else:require(Path('opportunity.json').read_text()==text,'opportunity mismatch')
