"""Additional test of selecting the lowest of four returns, with no fit by look."""
import itertools
from levels19 import *
from screen19 import GROUPS

def ranked(x):
    assert x.shape==(len(CASES),432)
    rank=np.argsort(x,axis=0,kind='stable')
    m=rank[0]
    low=np.take_along_axis(x,rank,axis=0)[:2]
    return m,low[1]-low[0]

def score_controls(v):
    # Enumerate the 4^4 independently paired numerical controls. A small
    # disagreement gets recorded even if it would not change a 3 dB decision.
    choices=np.asarray(CASES)
    ordinary=np.stack([v[c]['b'] for c in CASES])
    fit=np.stack([v[c]['fit_b'] for c in CASES])
    best,gap=ranked(ordinary)
    fbest,fgap=ranked(fit)
    z=np.stack([np.stack([v[c][tag] for c,tag in zip(CASES,tags)])
                for tags in itertools.product(REF,repeat=4)])
    assert z.shape==(256,4,432)
    ranks=z.argmin(1)
    runner=np.sort(z,axis=1)
    common=(ranks==best).all(0)
    robust=common&((runner[:,1]-runner[:,0])>TOL).all(0)
    # Independent conservative interval test. Exclude the selected design
    # when taking the lowest competing level.
    a=z.min(0);b=z.max(0)
    ii=np.arange(432)
    a[best,ii]=np.inf
    guaranteed_margin=a.min(0)-b[best,ii]
    equal(robust,guaranteed_margin>TOL)
    h=pd.DataFrame(dict(ordinary_best=choices[best],fit_best=choices[fbest],
        ordinary_gap_dB=gap,fit_gap_dB=fgap,all256_common=common,
        all256_clear=robust,guaranteed_margin_dB=guaranteed_margin))
    for k,c in enumerate(CASES):
        h[c+'_b_dBsm']=ordinary[k]
        h[c+'_fit_b_dBsm']=fit[k]
        h[c+'_b_depth_dB']=depth(ordinary[k])
        h[c+'_fit_b_depth_dB']=depth(fit[k])
    return h,z,ranks

def choices(ref,trial):
    out=[]
    names=np.asarray(CASES);ii=np.arange(432)
    for w in WIDTHS:
        v=ref[w]
        h,z,ranks=score_controls(v)
        for k in BASES:
            for kind in FITS:
                x=pd.concat([template(w),h],axis=1)
                x['method']=k;x['variant']=kind
                y=np.stack([trial[w,c,k,kind] for c in CASES])
                winner,gap=ranked(y)
                for i,c in enumerate(CASES):x[c+'_dBsm']=y[i]
                x['trial_best']=names[winner]
                x['gap_dB']=gap
                x['clear']=gap>TOL
                for ctrl,name in [('b','ordinary'),('fit_b','fit')]:
                    a=np.stack([v[c][ctrl] for c in CASES])
                    best=a.min(0)
                    regret=a[winner,ii]-best
                    x[name+'_right']=x.trial_best==x[name+'_best']
                    x[name+'_penalty_dB']=regret
                    x[name+'_over_half']=regret>TOL
                    x[name+'_over3']=regret>LIMIT
                    x[name+'_levels_pass']=(abs(a-y)<=LIMIT).all(0)
                    x[name+'_pass_wrong']=x[name+'_levels_pass']&~x[name+'_right']
                x['all256_right']=(ranks==winner).all(0)
                x['none_right']=(ranks!=winner).all(0)
                x['max_penalty_dB']=(z[:,winner,ii]-z.min(1)).max(0)
                x['any_over3']=x.max_penalty_dB>LIMIT
                assert (x.ordinary_penalty_dB>=0).all()
                equal(x.ordinary_right&(x.ordinary_gap_dB>0),
                      (x.ordinary_penalty_dB==0)&(x.ordinary_gap_dB>0))
                out.append(x)
    rows=pd.concat(out,ignore_index=True)
    grouped=[]
    for what,group in [('all',rows),('all256_clear',rows[rows.all256_clear])]:
        if group.empty:continue
        g=group.groupby(['width_deg','method','variant'],sort=False)
        summary=g[['clear','ordinary_right','ordinary_over_half','ordinary_over3','ordinary_levels_pass',
                   'ordinary_pass_wrong','fit_right','fit_over_half','fit_over3','fit_pass_wrong',
                   'all256_common','all256_right','none_right','any_over3']].sum()
        summary['n']=g.size()
        summary['ordinary_max_dB']=g.ordinary_penalty_dB.max()
        summary['fit_max_dB']=g.fit_penalty_dB.max()
        summary['all256_max_dB']=g.max_penalty_dB.max()
        grouped.append(summary.reset_index().assign(selection=what))
    return rows,pd.concat(grouped,ignore_index=True)

def agreement(x):
    out=[]
    for w,q in x.groupby('width_deg',sort=False):
        for scope,group in GROUPS.items():
            if len(group)==1:continue
            # Require each solver's lowest return to have a gap >0.5 dB
            # from its own runner-up. No reference level is tested here.
            z=pd.concat([q[(q.method==k)&(q.variant==v)] for k,v in group])
            g=z.groupby(KEY,sort=False)
            a=(g.trial_best.nunique()==1)&(g.gap_dB.min()>TOL)
            r=g.ordinary_right.all();f=g.fit_right.all()
            h=g.all256_right.all();s=g.all256_clear.all()
            m=g.ordinary_over_half.any()
            assert len(a)==432
            out.append(dict(scope=scope,width_deg=w,n=len(a),accepted=a.sum(),
                wrong=(a&~r).sum(),ordinary_over_half=(a&m).sum(),
                ordinary_over3=(a&g.ordinary_over3.any()).sum(),
                fit_wrong=(a&~f).sum(),all256_right=(a&h).sum(),
                all256_clear=(a&s).sum(),wrong_clear=(a&s&~r).sum(),
                missed_clear=(~a&s).sum()))
    return pd.DataFrame(out)
