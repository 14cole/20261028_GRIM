"""Rank screens use solver predictions alone. Reference masks only score them."""
from levels19 import *

GROUPS={k+'_'+v:[(k,v)] for k in BASES for v in FITS}
for v in FITS:GROUPS[v]=[(k,v) for k in BASES]
for k in BASES:GROUPS[k+'_fitted']=[(k,v) for v in FITS[1:]]
GROUPS['fitted']=[(k,v) for k in BASES for v in FITS[1:]]
GROUPS['pooled']=[(k,v) for k in BASES for v in FITS]
RULES=['unfiltered','same','same_close','cross_signal']

def prediction(a,x):
    d=x-a
    out=pd.DataFrame(dict(D_span_dB=np.ptp(a,axis=0),X_span_dB=np.ptp(x,axis=0),
             low_dB=d.min(0),high_dB=d.max(0),
             low_cross_dB=x.min(0)-a.max(0),high_cross_dB=x.max(0)-a.min(0)))
    out['unfiltered']=True
    out['same']=(out.low_dB>TOL)|(out.high_dB<-TOL)
    out['same_close']=out.same&(out.D_span_dB<=TOL)&(out.X_span_dB<=TOL)
    out['cross_signal']=(out.low_cross_dB>TOL)|(out.high_cross_dB<-TOL)
    values=(x[:,None,:]-a[None,:,:]).reshape(-1,432)
    equal(out.cross_signal,(values>TOL).all(0)|(values<-TOL).all(0))
    equal(out.same,(d>TOL).all(0)|(d<-TOL).all(0))
    return out

def scores(x):
    rows=[]
    for (c,width),q in x.groupby(PAIRKEY,sort=False):
        groups={key:h.reset_index(drop=True) for key,h in q.groupby(['method','variant'],sort=False)}
        first=groups['T12','plain']
        for y in groups.values():
            equal(y[KEY+MASK],first[KEY+MASK])
        for scope,group in GROUPS.items():
            a=np.stack([groups[key].D_dBsm for key in group])
            b=np.stack([groups[key].X_dBsm for key in group])
            t=prediction(a,b)
            base=first[KEY+MASK+['case','width_deg','GHz','region','X_depth_dB','depth_bin','size_bin',
                          'ref_signal','ref_same_sign','ref_min_dB','ref_max_dB','b_change_dB','fit_b_change_dB']]
            r=pd.concat([base,t],axis=1)
            r['scope']=scope;r['trial_count']=len(group)
            for col in ['ordinary_right','ordinary_level_pass','fit_right','fit_level_pass',
                        'ordinary_right_and_pass','fit_right_and_pass','all16_right','all16_pass',
                        'ref_signal','matched_pass','matched_right']:
                r[col]=np.stack([groups[g][col] for g in group]).all(0)
            for name,suffix in [('ordinary_','b'),('fit_','fit_b')]:
                delta=first[suffix+'_change_dB'].to_numpy()
                change=b-a
                miss=np.any(abs(change-delta)>LIMIT,axis=0)
                r[name+'miss']=miss
                r[name+'wrong']=~r[name+'right']
                equal(r[name+'right'],(change*delta>0).all(0))
                equal(r[name+'right_and_pass'],r[name+'right']&~miss)
            r['all16_opposed']=(r.ref_same_sign&
                (((r.ref_max_dB<0)&(r.low_dB>0))|((r.ref_min_dB>0)&(r.high_dB<0))))
            r['both_right_and_pass']=r.ordinary_right_and_pass&r.fit_right_and_pass
            r['all16_right_and_pass']=r.all16_right&r.all16_pass
            r['all16_cross_pass']=(r.high_cross_dB-r.ref_min_dB<=LIMIT)&(r.ref_max_dB-r.low_cross_dB<=LIMIT)
            r['all16_cross_clear']=((r.low_cross_dB>TOL)&(r.ref_min_dB>TOL))|((r.high_cross_dB<-TOL)&(r.ref_max_dB<-TOL))
            rows.append(r)
    return pd.concat(rows,ignore_index=True)

def counts(x):
    """One score per direction, regardless of how many estimates a rule combines."""
    flags=['eligible','ref_same_sign','ref_signal','ordinary_miss','ordinary_wrong','ordinary_right_and_pass',
           'ordinary_level_pass','fit_miss','fit_wrong','fit_right_and_pass','fit_level_pass',
           'both_right_and_pass','all16_right','all16_pass','all16_right_and_pass','all16_opposed',
           'all16_cross_pass','all16_cross_clear']
    out=[]
    for sel,q in selected(x):
        if len(q)==0:continue
        for region in ['all','broadside','oblique']:
            z=q if region=='all' else q[q.region==region]
            if len(z)==0:continue
            groups=PAIRKEY+['scope']
            group=z.groupby(groups,sort=False)
            for rule in RULES:
                accepted=z[z[rule]].groupby(groups,sort=False)
                v=accepted[flags].sum().reindex(group.size().index,fill_value=0)
                v['accepted']=accepted.size().reindex(v.index,fill_value=0)
                v['n']=group.size()
                v['not_eligible']=v.accepted-v.eligible
                v['rejected_good']=group.ordinary_right_and_pass.sum()-v.ordinary_right_and_pass
                v['rejected_bad']=v.n-v.accepted-v.rejected_good
                v['rejected_eligible']=group.eligible.sum()-v.eligible
                v['bad_accepted']=v.accepted-v.ordinary_right_and_pass
                v['rejected_both_good']=group.both_right_and_pass.sum()-v.both_right_and_pass
                v['rejected_all16_good']=group.all16_right_and_pass.sum()-v.all16_right_and_pass
                assert (v>=0).all().all()
                equal(v.n,v.accepted+v.rejected_good+v.rejected_bad)
                out.append(v.reset_index().assign(selection=sel,screen=rule,region=region))
    return pd.concat(out,ignore_index=True)
