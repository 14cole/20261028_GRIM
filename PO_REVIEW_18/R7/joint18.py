"""Unchanged paired agreement thresholds. Scores never enter the screen."""
from pairs18 import KEY,MASK,FREQ,TESTS,REF,np,pd,check,equal,selections
SCREENS=['unfiltered','same','same_close','cross_signal']

def screens(a,c):
    """Use only two sets of predicted levels. Rows index trial configurations."""
    d=c-a
    t=pd.DataFrame(dict(A_span_dB=np.ptp(a,axis=0),C_span_dB=np.ptp(c,axis=0),
        min_matched_dB=d.min(0),max_matched_dB=d.max(0),
        min_cross_dB=c.min(0)-a.max(0),max_cross_dB=c.max(0)-a.min(0)))
    t['unfiltered']=True
    t['same']=(t.min_matched_dB>.5)|(t.max_matched_dB<-.5)
    t['same_close']=t.same&(t.A_span_dB<=.5)&(t.C_span_dB<=.5)
    t['cross_signal']=(t.min_cross_dB>.5)|(t.max_cross_dB<-.5)
    # Exhaustively check that the min/max test covers every ordered trial pair.
    mixed=c[:,None,:]-a[None,:,:]
    equal(t.cross_signal,(mixed>.5).all((0,1))|(mixed<-.5).all((0,1)))
    return t

def by_tag(q):
    v={t:[] for t in FREQ}
    for (tag,k,s),table in q.groupby(['tag','method','variant'],sort=False):
        assert k in ['T12','G12'] and s in TESTS
        v[tag].append(table.reset_index(drop=True))
    for g in v.values():
        for u in g:
            equal(u[KEY+MASK],v['center'][0][KEY+MASK])
    return v

def trials(g):
    return np.stack([s.A_dBsm for s in g]),np.stack([s.C_dBsm for s in g])

def score(g,ref):
    """One verdict per angle regardless of the number of trial settings."""
    z=g[0]
    a,c=trials(g)
    d=c-a
    lo=c.min(0)-a.max(0)
    hi=c.max(0)-a.min(0)
    t=pd.DataFrame()
    for name in ['ordinary','fit']:
        r=z[name+'_change_dB'].to_numpy()
        t[name+'_right']=(r*d>0).all(0)
        t[name+'_pass']=(abs(r-d)<=3.).all(0)
        t[name+'_level_pass']=((abs(a-z[name+'_A_dBsm'].to_numpy())<=3.)&
                              (abs(c-z[name+'_C_dBsm'].to_numpy())<=3.)).all(0)
        t[name+'_cross_right']=(lo*r>0)&(hi*r>0)
        t[name+'_cross_pass']=(abs(lo-r)<=3.)&(abs(hi-r)<=3.)
    t['both_right_and_pass']=t.ordinary_right&t.fit_right&t.ordinary_pass&t.fit_pass
    if z.tag.iloc[0]=='center':
        t['all16_pass']=(hi-ref.four_low_dB<=3.)&(ref.four_high_dB-lo<=3.)
        t['all16_clear']=((hi<-.5)&(ref.four_high_dB<-.5))|((lo>.5)&(ref.four_low_dB>.5))
        refs=np.stack([ref[j+'_C_dBsm']-ref[i+'_A_dBsm'] for i in REF for j in REF])
        mixed=(c[:,None,:]-a[None,:,:]).reshape(-1,len(z))
        equal(t.all16_pass,(abs(mixed[:,None,:]-refs[None,:,:])<=3.).all((0,1)))
        equal(t.all16_clear,((mixed>.5).all(0)&(refs>.5).all(0))|
                           ((mixed<-.5).all(0)&(refs<-.5).all(0)))
    return t

def joint(x,ref):
    rows=[]
    for variant in TESTS+['pooled']:
        v=x[x.method.isin(['T12','G12'])]
        if variant!='pooled':v=v[v.variant==variant]
        grouped=by_tag(v)
        first=grouped['center'][0]
        verdicts={f:score(g,ref) for f,g in grouped.items()}
        keys=list(verdicts['low'])
        for source in ['center','three']:
            use=grouped['center'] if source=='center' else sum(grouped.values(),[])
            # Neither eligible nor any control value is passed to screens.
            flags=screens(*trials(use))
            out=pd.concat([first[KEY+MASK+['region','depth_dB','depth_bin']],flags],axis=1)
            out['scope']=variant
            out['screen_from']=source
            for f,t in verdicts.items():
                for col in t:out[f+'_'+col]=t[col]
            for col in keys:
                out['all_'+col]=np.stack([t[col] for t in verdicts.values()]).all(0)
            rows.append(out)
    data=pd.concat(rows,ignore_index=True)
    # Transfer the center screen to each endpoint. Score the trial predictions
    # and references at their common physical frequency in every case.
    counts=[]
    for (variant,source),block in data.groupby(['scope','screen_from'],sort=False):
        for sel,q in selections(block):
            for reg in ['both','oblique','broadside']:
                z=q if reg=='both' else q[q.region==reg]
                for screen in SCREENS:
                    g=z[z[screen]]
                    row=dict(scope=variant,screen_from=source,selection=sel,region=reg,
                             screen=screen,n=len(z),accepted=len(g),
                             center_all16_miss=(~g.center_all16_pass).sum(),
                             center_all16_clear=g.center_all16_clear.sum())
                    for f in [*FREQ,'all']:
                        for col in keys:
                            row[f+'_'+col]=g[f+'_'+col].sum()
                        # Explicitly distinguish rejecting a good comparison
                        # from admitting a wrong or inaccurate one.
                        row[f+'_wrong']=(~g[f+'_ordinary_right']).sum()
                        row[f+'_miss']=(~g[f+'_ordinary_pass']).sum()
                        good=z[f+'_ordinary_right']&z[f+'_ordinary_pass']
                        row[f+'_rejected_good']=(~z[screen]&good).sum()
                    counts.append(row)
    return data,pd.DataFrame(counts)
