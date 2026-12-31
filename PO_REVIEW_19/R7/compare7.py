"""Round 19 D7 refinement. Previous close flags use only stored grids a and b."""
from audit7 import *

def amp(z,m):
    if m=='bare':return tile(z['bare'])
    if m=='increment':return z['amp'][0]-tile(z['bare'])
    return z['amp'][CHOICES.index(m)]

def ranges(data):
    r=trial.new('D7','D',7.)
    for g,z in data.items():
        for m in CHOICES+['bare','increment']:
            r[g+'_'+m+'_dBsm']=db(amp(z,m)).ravel()
        r[g+'_fit_shift_dB']=r[g+'_w1_dBsm']-r[g+'_plain_dBsm']
    r['depth_dB']=trial.depth(r.c_plain_dBsm.to_numpy())
    r['bin_dB']=10*(r.depth_dB//10).astype(int)
    for key in ['ab','bc','abc']:
        v=np.stack([db(data[g]['amp']) for g in key])
        r[key+'_range_dB']=np.ptp(v[:,[0,2]],axis=(0,1)).ravel()
        r[key+'_wide_dB']=np.ptp(v,axis=(0,1)).ravel()
        r[key+'_close']=r[key+'_range_dB']<=.5
        r[key+'_over3']=r[key+'_range_dB']>3.
    saved=pd.read_csv(BASE/'R2/range.csv.gz')
    saved=saved[saved.run=='D7']
    assert len(saved)==432
    for k in trial.KEY:np.testing.assert_array_equal(r[k],saved[k])
    np.testing.assert_allclose(r.ab_range_dB,saved.four_range_dB,atol=1.e-10,rtol=0.)
    np.testing.assert_array_equal(r.ab_close,saved.four_close)
    assert r.ab_close.sum()==224
    return r

def steps(data,r):
    out=[]
    for m in CHOICES+['bare','increment']:
        a,b,c=[amp(data[g],m) for g in 'abc']
        before=(db(b)-db(a)).ravel()
        for pair in ['ab','bc','ac']:
            u,v=[data[g] for g in pair]
            x,y=amp(u,m),amp(v,m)
            d=fields.table(x,y,r.abc_range_dB.to_numpy().reshape(72,3,2))
            d['pair']=pair
            d['method']=m
            d['GHz']=7.
            d['previous_dB']=before
            d['step_mm']=1000*abs(y-x).ravel()
            d['ab_close']=r.ab_close
            d['bc_close']=r.bc_close
            d['abc_close']=r.abc_close
            d['ab_range_dB']=r.ab_range_dB
            d['bc_range_dB']=r.bc_range_dB
            for key,field in [('first',x),('second',y)]:
                d[key+'_real_m']=field.real.ravel()
                d[key+'_imag_m']=field.imag.ravel()
            for key,t in [('3',3.),('half',.5)]:
                previous=abs(before)>t
                current=d.abs_dB>t
                d['recovered_'+key]=previous&~current
                d['new_'+key]=~previous&current
                plain=(db(v['amp'][0])-db(u['amp'][0])).ravel()
                d['gain_'+key]=(abs(plain)>t)&~current
                d['loss_'+key]=(abs(plain)<=t)&current
                d['close_over_'+key]=r.ab_close&current
            i=CHOICES.index(m) if m in CHOICES else 0
            for key in ['inner','held','fin','surface']:
                d['first_'+key]=tile(u[key][i]).ravel()
                d['second_'+key]=tile(v[key][i]).ravel()
            norm=lambda h:np.linalg.norm(h,axis=0)
            d['root_relative']=tile(norm(v['binned'][i]-u['binned'][i])/norm(u['binned'][i])).ravel()
            d['root_over10']=d.root_relative>.1
            d['root_silent']=d.root_over10&~d.over_half
            out.append(d)
    d=pd.concat(out,ignore_index=True)
    before=d[d.pair=='ab']
    saved=pd.read_csv(BASE/'R2/levels.csv.gz',usecols=trial.KEY+['run','method','test','signed_dB'])
    saved=saved[(saved.run=='D7')&saved.test.isin(['grid','bare','increment'])].copy()
    saved.loc[saved.test!='grid','method']=saved.loc[saved.test!='grid','test']
    key=['method']+trial.KEY
    np.testing.assert_allclose(before.sort_values(key).signed_dB,saved.sort_values(key).signed_dB,atol=1.e-10,rtol=0.)
    return d

def screens(d):
    out=[]
    for m in ['plain','w1','w10']:
        q=d[(d.pair=='bc')&(d.method==m)]
        for key,predict in [('ab_step',abs(q.previous_dB)),('ab_range',q.ab_range_dB)]:
            for flag in [.5,3.]:
                p=predict>flag
                for target in [.5,3.]:
                    y=q.abs_dB>target
                    out.append(dict(method=m,screen=key,flag_dB=flag,target_dB=target,n=len(q),
                        flagged=p.sum(),positive=y.sum(),hit=(p&y).sum(),false_alarm=(p&~y).sum(),
                        missed=(~p&y).sum(),clear=(~p&~y).sum(),max_unflagged_dB=q.loc[~p,'abs_dB'].max()))
    return pd.DataFrame(out)

def comparisons(data,r,z):
    out=[]
    for k in trial.FEATURES:
        a=z[k+'_amp']
        for i,m in enumerate(trial.FIT):
            for g,h in [('b','c'),('c','b')]:
                refs={'ref':data[g]['amp'][0],'fit':data[g]['amp'][2],
                      'other':data[h]['amp'][0],'other_fit':data[h]['amp'][2],
                      'coarse':data['a']['amp'][0],'coarse_fit':data['a']['amp'][2]}
                q=trial.compare('D7','D',7.,k,m,a[i],a[0],a[1],refs)
                q['grid']=g
                np.testing.assert_allclose(q.range_dB,r.abc_range_dB,rtol=0.,atol=1.e-10)
                q['ab_close']=r.ab_close
                q['bc_close']=r.bc_close
                q['abc_close']=r.abc_close
                q['fit_over_half']=abs(q.fit_delta_dB)>.5
                for source in ['','fit_']:
                    old=q[('other_fit' if source else 'other')+'_miss']
                    actual=q[('fit' if source else 'ref')+'_miss']
                    q[source+'recovered']=old&~actual
                    q[source+'new']=~old&actual
                    q[source+'old_close_miss']=q.ab_close&actual
                q['fit_bin_dB']=10*(q.fit_depth_dB//10).astype(int)
                out.append(q)
    d=pd.concat(out,ignore_index=True)
    u=d[d.grid=='b'].reset_index(drop=True)
    v=d[d.grid=='c'].reset_index(drop=True)
    for col in ['method','variant','level_dBsm','real_m','imag_m','all_pass','all_miss','split']+trial.KEY:
        np.testing.assert_array_equal(u[col],v[col])
    for key in ['ref','fit']:
        other='other' if key=='ref' else 'other_fit'
        np.testing.assert_array_equal(u[key+'_delta_dB'],v[other+'_delta_dB'])
    return d

def grid_summary(d,by):
    agg=dict(n=('az_deg','size'),median_dB=('abs_dB','median'),max_dB=('abs_dB','max'),
       max_step_mm=('step_mm','max'),median_root=('root_relative','median'),max_root=('root_relative','max'),
       held_rms=('second_held',trial.rms),fin_rms=('second_fin',trial.rms),surface_rms=('second_surface',trial.rms))
    for k in d.select_dtypes('bool').columns:agg[k]=(k,'sum')
    return d.groupby(['method','pair']+by,sort=False).agg(**agg).reset_index()

def trial_summary(d,by):
    # Both primary and W1 scores here use the primary depth bins. The separate
    # fit_depth table uses the W1 cut for W1 scores.
    agg=dict(n=('pol','size'),median_dB=('abs_dB','median'),max_dB=('abs_dB','max'),
             fit_median_dB=('fit_abs_dB','median'),fit_max_dB=('fit_abs_dB','max'))
    for k in d.select_dtypes('bool').columns:agg[k]=(k,'sum')
    return d.groupby(['method','variant','grid']+by,sort=False).agg(**agg).reset_index()

def tables():
    data,out=load()
    r=ranges(data)
    g=steps(data,r)
    d=comparisons(data,r,archived_trial())
    assert len(g)==21*432 and len(d)==12*432
    out.update({'ranges.csv.gz':r,'levels.csv.gz':g,'flags.csv':screens(g),'trials.csv.gz':d})
    for suffix,by in [('',[]),('_depth',['bin_dB']),('_cuts',['el_deg','pol'])]:
        out['steps'+suffix+'.csv']=grid_summary(g,by)
        out['trials'+suffix+'.csv']=trial_summary(d,by)
    out['trials_fit_depth.csv']=trial_summary(d,['fit_bin_dB'])
    for key in ['ab','bc','abc']:
        p=key+'_close'
        out['steps_'+p+'.csv']=grid_summary(g[g[p]],[])
        out['trials_'+p+'.csv']=trial_summary(d[d[p]],[])
    return out
