"""Freeze the same numerical controls, weights, looks and directions on A and C."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R4'))
from metrics18 import KEY,TESTS,SPACES,GHZ,pd,np,rms,save

def sources():
    frames=[]
    for c,n in [('A',4),('C',5)]:
        x=pd.read_csv(HERE.parent/f'R{n}/levels.csv.gz')
        assert (x.case==c).all() and len(x)==len(SPACES)*len(TESTS)*len(GHZ)*432
        assert set(x.variant)==set(TESTS)
        frames.append(x)
    d=pd.concat(frames,ignore_index=True)
    # Use only body and tipward sites held back from every fit.
    d['inside']=d.body_better&d.tipward_better
    d['joint_hit']=d.inside&d.gain
    d['joint_fail']=d.inside&d.loss
    d['joint_closer']=d.inside&d.closer
    return d

def frequency(d):
    steps=[];alarms=[]
    for (c,m),q in d.groupby(['case','method'],sort=False):
        for v in TESTS:
            t={k:q[(q.variant==v)&(q.tag==k)].reset_index(drop=True) for k in GHZ}
            base=t['center']
            for u in t.values():
                pd.testing.assert_frame_equal(base[KEY],u[KEY])
                assert len(u)==432
            x=base[KEY+['region','case','method','variant','level_dBsm','ref_dBsm','depth_dB',
                'bin_dB','over3','delta_dB','fit_miss','five_range_dB','five_close']].copy()
            x['low_dBsm']=t['low'].level_dBsm
            x['high_dBsm']=t['high'].level_dBsm
            x['range_dB']=np.ptp([u.level_dBsm for u in t.values()],axis=0)
            x['ref_range_dB']=np.ptp([u.ref_dBsm for u in t.values()],axis=0)
            x['alarm']=x.range_dB>.5
            x['hit']=x.alarm&x.over3
            x['false_alarm']=x.alarm&~x.over3
            x['missed']=~x.alarm&x.over3
            x['quiet_pass']=~x.alarm&~x.over3
            x['any_fail']=np.any([u.over3 for u in t.values()],axis=0)
            x['quiet_miss_any']=x.any_fail&~x.alarm
            x['any_fit_fail']=np.any([u.fit_miss for u in t.values()],axis=0)
            x['any_both_fail']=np.any([u.both_miss for u in t.values()],axis=0)
            alarms.append(x)
            for a,b in [('center','low'),('center','high'),('low','high')]:
                r,s=t[a],t[b]
                h=r[KEY+['region','case','method','variant']].copy()
                h['first']=a;h['second']=b
                h['first_GHz']=r.GHz;h['second_GHz']=s.GHz
                h['first_dBsm']=r.level_dBsm;h['second_dBsm']=s.level_dBsm
                h['delta_dB']=s.level_dBsm-r.level_dBsm
                h['ref_first_dBsm']=r.ref_dBsm;h['ref_second_dBsm']=s.ref_dBsm
                h['ref_step_dB']=s.ref_dBsm-r.ref_dBsm
                h['fit_step_dB']=s.fit_dBsm-r.fit_dBsm
                h['step_error_dB']=h.delta_dB-h.ref_step_dB
                h['fit_step_error_dB']=h.delta_dB-h.fit_step_dB
                h['actual_over3']=abs(h.delta_dB)>3.
                h['miss']=abs(h.step_error_dB)>3.
                h['fit_miss']=abs(h.fit_step_error_dB)>3.
                h['baseline_step_dB']=s.original_dBsm-r.original_dBsm
                prev=abs(h.baseline_step_dB-h.ref_step_dB)>3.
                h['gain']=prev&~h.miss;h['loss']=~prev&h.miss
                h['ref_depth_dB']=r.depth_dB;h['bin_dB']=r.bin_dB
                h['trial_depth_dB']=r.level_dBsm.groupby([r.el_deg,r.pol]).transform('max')-r.level_dBsm
                steps.append(h)
    return pd.concat(steps,ignore_index=True),pd.concat(alarms,ignore_index=True)

def options(d):
    trial=[]
    for (c,m,t),s in d.groupby(['case','method','tag'],sort=False):
        q=s[s.variant=='W1'].reset_index(drop=True)
        family=s[s.variant.isin(['weak','W1','strong'])]
        f=family.groupby(KEY,sort=False)
        span=(f.level_dBsm.max()-f.level_dBsm.min()).to_numpy()
        np.testing.assert_array_equal(q[KEY].to_numpy(),f.size().reset_index()[KEY].to_numpy())
        for v,u in s.groupby('variant',sort=False):
            a=u.reset_index(drop=True)
            pd.testing.assert_frame_equal(q[KEY],a[KEY])
            w=a[KEY+['case','tag','GHz','region','method','variant','ref_dBsm','fit_dBsm','level_dBsm',
              'depth_dB','bin_dB','delta_dB','over3','fit_miss','body','tipward','five_close','five_range_dB']].copy()
            w['W1_dBsm']=q.level_dBsm
            w['shift_dB']=w.level_dBsm-q.level_dBsm
            w['W1_body']=q.body;w['W1_tipward']=q.tipward
            w['body_down']=a.body<q.body
            w['tipward_down']=a.tipward<q.tipward
            w['inside_down']=w.body_down&w.tipward_down
            w['gain']=q.over3&~a.over3
            w['loss']=~q.over3&a.over3
            w['fit_gain']=q.fit_miss&~a.fit_miss
            w['fit_loss']=~q.fit_miss&a.fit_miss
            w['interior_better_lost']=w.inside_down&w.loss
            w['weight_span_dB']=span
            w['weight_agree']=span<=.5
            w['W1_miss_despite_weight_agreement']=w.weight_agree&q.over3
            w['shift_over3']=abs(w.shift_dB)>3
            trial.append(w)
    return pd.concat(trial,ignore_index=True)

def group(d,by,flags,extras):
    keys=['case','method','variant']+by
    agg=dict(n=('pol','size'))
    for k in flags.split():agg[k]=(k,'sum')
    agg.update(extras)
    return d.groupby(keys,sort=False).agg(**agg).reset_index()

def tables(d):
    s,a=frequency(d);t=options(d)
    result={'changes.csv.gz':s,'screen.csv.gz':a,'settings.csv.gz':t}
    largest=lambda x:x.abs().max()
    for name,keys in [('',[]),('_depth',['bin_dB']),('_cuts',['el_deg','pol'])]:
        result['sensitivity'+name+'.csv']=group(d,keys,
            'over3 gain loss fit_miss fit_gain fit_loss both_miss body_better tipward_better inside joint_hit joint_fail joint_closer',
            dict(body=('body',rms),tipward=('tipward',rms),surface=('scaled_surface','median'),worst=('delta_dB',largest)))
        result['step'+name+'.csv']=group(s,['first','second']+keys,
            'actual_over3 miss fit_miss gain loss',
            dict(max_shift=('delta_dB',largest),worst=('step_error_dB',largest)))
        result['alarms'+name+'.csv']=group(a,keys,
            'over3 hit false_alarm missed quiet_pass any_fail quiet_miss_any any_fit_fail',dict(max_range=('range_dB','max')))
        result['options'+name+'.csv']=group(t,keys,
            'over3 gain loss fit_miss fit_gain fit_loss body_down tipward_down inside_down interior_better_lost weight_agree W1_miss_despite_weight_agreement shift_over3',
            dict(max_shift=('shift_dB',largest)))
    result['options_freq.csv']=group(t,['tag'],'over3 gain loss fit_miss fit_gain fit_loss body_down tipward_down weight_agree W1_miss_despite_weight_agreement',{})
    result['stable.csv']=group(d[d.five_close],[],'over3 gain loss fit_miss fit_gain fit_loss both_miss inside joint_hit joint_fail',{})
    return result

def main(make):
    d=sources()
    files=tables(d)
    from center18 import sensitivity
    files.update(sensitivity(HERE))
    for name,f in files.items():
        assert np.isfinite(f.select_dtypes('number')).all().all(),name
        save(HERE,name,f,make)
    if make:
        from variants18 import draw
        draw(HERE,d,files['changes.csv.gz'])
    print('Checked',len(d),'trial levels,',len(files['changes.csv.gz']),'signed changes, all settings and center alarms.')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
