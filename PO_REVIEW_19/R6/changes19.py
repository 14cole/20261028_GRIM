"""Check trial sign, change size and level against each numerical control."""
from levels19 import *

def compare(q,ref,prefix):
    change=q[ref+'_change_dB']
    diff=q.change_dB-change
    e1=q.D_dBsm-q[ref+'_D_dBsm']
    e2=q.X_dBsm-q[ref+'_X_dBsm']
    close(diff,e2-e1)
    levels=(abs(e1)<=LIMIT)&(abs(e2)<=LIMIT)
    right=(q.change_dB*change)>0.
    large=abs(diff)>LIMIT
    q[prefix+'D_error_dB']=e1
    q[prefix+'X_error_dB']=e2
    q[prefix+'error_dB']=diff
    q[prefix+'abs_dB']=abs(diff)
    q[prefix+'right']=right
    q[prefix+'over3']=large
    q[prefix+'over_half']=abs(diff)>TOL
    q[prefix+'right_and_pass']=right&~large
    q[prefix+'level_pass']=levels
    q[prefix+'pass_wrong']=levels&~right
    q[prefix+'pass_miss']=levels&large

def transitions(q,prefix,u):
    right=q[prefix+'right'];miss=q[prefix+'over3']
    q[prefix+'gain']=u[prefix+'over3']&~miss
    q[prefix+'loss']=~u[prefix+'over3']&miss
    q[prefix+'sign_gain']=right&~u[prefix+'right']
    q[prefix+'sign_loss']=~right&u[prefix+'right']

def pairs(ref,trial):
    rows=[]
    for (c,w),b in ref.groupby(PAIRKEY,sort=False):
        b=b.reset_index(drop=True)
        refs=np.stack([b[j+'_X_dBsm']-b[i+'_D_dBsm'] for i in REF for j in REF])
        close(b.ref_min_dB,refs.min(0));close(b.ref_max_dB,refs.max(0))
        for k in BASES:
            for v in FITS:
                q=b.copy()
                q['method']=k;q['variant']=v
                q['D_dBsm']=trial[w,'D',k,v];q['X_dBsm']=trial[w,c,k,v]
                q['change_dB']=q.X_dBsm-q.D_dBsm
                q['D_trial_depth_dB']=depth(q.D_dBsm)
                q['X_trial_depth_dB']=depth(q.X_dBsm)
                q['clear']=abs(q.change_dB)>TOL
                for tag,p in [('b','ordinary_'),('fit_b','fit_')]:
                    compare(q,tag,p)
                if v=='plain':plain=q.copy()
                for p in ['ordinary_','fit_']:transitions(q,p,plain)
                q['trial_step_dB']=q.change_dB-plain.change_dB
                q['both_pass']=~q.ordinary_over3&~q.fit_over3
                q['both_right']=q.ordinary_right&q.fit_right
                q['both_right_and_pass']=q.both_pass&q.both_right
                q['matched_right']=True
                q['matched_pass']=True
                for g in REF:
                    q['matched_right']&=q[g+'_change_dB']*q.change_dB>0
                    q['matched_pass']&=abs(q[g+'_change_dB']-q.change_dB)<=LIMIT
                q['strong_ref_error_dB']=q.change_dB-q.strong_b_change_dB
                q['strong_ref_right']=q.change_dB*q.strong_b_change_dB>0
                q['strong_ref_over3']=abs(q.strong_ref_error_dB)>LIMIT
                d=q.change_dB.to_numpy()
                q['ref_right_count']=(refs*d>0).sum(0)
                q['ref_miss_count']=(abs(refs-d)>LIMIT).sum(0)
                q['ref_worst_dB']=np.max(abs(refs-d),axis=0)
                q['all16_right']=q.ref_right_count==16
                q['all16_pass']=q.ref_miss_count==0
                q['all16_wrong']=q.ref_right_count==0
                q['all16_miss']=q.ref_miss_count==16
                equal(q.all16_right,(q.ref_min_dB*d>0)&(q.ref_max_dB*d>0))
                equal(q.all16_pass,(q.ref_max_dB-d<=LIMIT)&(d-q.ref_min_dB<=LIMIT))
                rows.append(q)
    out=pd.concat(rows,ignore_index=True)
    assert len(out)==3*len(WIDTHS)*len(BASES)*len(FITS)*432
    assert not out.duplicated(TRIALKEY+KEY).any()
    return out

SUM=['clear','both_right','both_pass','both_right_and_pass','matched_pass','matched_right',
     'strong_ref_right','strong_ref_over3','all16_pass','all16_right','all16_wrong','all16_miss']
AGG=['right','over3','over_half','level_pass','pass_wrong','pass_miss','right_and_pass',
     'gain','loss','sign_gain','sign_loss']

def totals(x,by):
    out=[]
    fields=SUM+[p+k for p in ['ordinary_','fit_'] for k in AGG]
    for flag,z in selected(x):
        if len(z)==0:continue
        g=z.groupby(TRIALKEY+by,sort=False)
        y=g[fields].sum()
        y['n']=g.size()
        y['ordinary_max_dB']=g.ordinary_abs_dB.max()
        y['ordinary_median_dB']=g.ordinary_abs_dB.median()
        y['fit_max_dB']=g.fit_abs_dB.max()
        y['fit_median_dB']=g.fit_abs_dB.median()
        y['all16_max_dB']=g.ref_worst_dB.max()
        out.append(y.reset_index().assign(selection=flag))
    t=pd.concat(out,ignore_index=True)
    u=t[t.variant=='plain'].reset_index(drop=True)
    for v in FITS[1:]:
        q=t[t.variant==v].reset_index(drop=True)
        cols=PAIRKEY+['selection','method','n']+by
        equal(u[cols],q[cols])
        for p in ['ordinary_','fit_']:
            equal(q[p+'over3'],u[p+'over3']-q[p+'gain']+q[p+'loss'])
            equal(q[p+'right'],u[p+'right']+q[p+'sign_gain']-q[p+'sign_loss'])
    return t
