"""Read only saved fields. Hold the reference and acceptance sets fixed."""
import sys
from pathlib import Path
HERE17=Path(__file__).resolve().parent
R16=HERE17.parents[1]/'PO_REVIEW_16'
sys.path.insert(0,str(R16/'R1'))
from results import *
sys.path[:0]=[str(HERE),str(R16/'R5')]
from sensitivity import sensitivity
STAGES={'base':R16/'R5','higher':HERE17,'direct':HERE17.parent/'R5'}
METHODS=['T12','L12','G12']
SELS=['eligible','four_eligible','four_stable','cross','four_cross']

def get(case,stages):
    data={};levels_all=[];times=[]
    for stage in stages:
        folder=STAGES[stage]
        z=dict(np.load(folder/(case+'.npz')))
        assert z['what']==case
        if stage=='base':
            common=z
            ids=[list(z['labels']).index(label) for label in METHODS]
            for field in ['labels','stats','diag']:z[field]=z[field][ids]
        else:
            for k in ['ed','mask','sides','points','ratio','N','root','root_xyz','az','el']:
                np.testing.assert_array_equal(common[k],z[k])
            np.testing.assert_allclose(common['body_cond'],z['body_cond'],rtol=1.e-9,atol=1.e-10)
        if stage=='direct':
            assert np.all(z['correction_cost']>0)
            for k in ['audit','body_cond','window_check','projected_error']:
                np.testing.assert_allclose(data['higher'][k],z[k],atol=1.e-9,rtol=1.e-9)
        audit(z,case,True,['12'])
        data[stage]=z
        levels_all.append(levels(z,case,True).assign(stage=stage))
        times.append(costs(z,case).assign(stage=stage))
    return data,pd.concat(levels_all,ignore_index=True),pd.concat(times,ignore_index=True)

def compare(case,data,d):
    rows=[]
    for k in METHODS:
        amplitudes=[];roots=[];samples=[]
        for name,z in data.items():
            a=z[k+'_amp'];r=z[k+'_root']
            v=d[(d.method==k)&(d.stage==name)].reset_index(drop=True)
            for i,earlier in enumerate(list(data)[:len(amplitudes)]):
                x=observed(a,amplitudes[i])
                u=samples[i]
                x['case']=case;x['method']=k;x['first']=earlier;x['second']=name
                x['root_rel']=repeat(relative(r,roots[i]))
                x['root_above10']=x.root_rel>.1
                x['root_better']=v.F871_r18<u.F871_r18
                x['mm']=1000*abs(a-amplitudes[i]).ravel()
                x['F871_dBsm']=u.ref_dBsm
                x['F871_depth_dB']=u.depth_dB
                x['first_error_dB']=u.delta_dB
                x['second_error_dB']=v.delta_dB
                x['level_better']=v.abs_dB<u.abs_dB
                x['gained']=u.over3&~v.over3
                x['lost']=~u.over3&v.over3
                x['level_close_root_far']=(~x.over_half)&x.root_above10
                rows.append(x)
            amplitudes.append(a);roots.append(r);samples.append(v)
    return pd.concat(rows,ignore_index=True)

def reference():
    tab=pd.read_csv(R16/'R4/change.csv')
    ctrl=pd.read_csv(R16/'R3/paired.csv.gz')
    for a,b in zip(KEY+SELS,KEY+['half_eligible','four_eligible','four_stable','half_robust','four_cross']):
        np.testing.assert_array_equal(tab[a],ctrl[b])
    for a,b in zip(['F871','S24','fit16','fit24'],['half_F871','half_S24','fit_F871','fit_S24']):
        for k in ['A_dBsm','B_dBsm','change_dB']:
            np.testing.assert_allclose(tab[a+'_'+k],ctrl[b+'_'+k],atol=1.e-9,rtol=0)
    return tab

def pairs(d,tab):
    fields=KEY+['GHz','region','depth_dB','depth_bin','A_depth_dB','four_low_dB','four_high_dB']+SELS
    for k in ['F871','S24','fit16','fit24','po','option']:
        fields.extend([k+'_'+q for q in ['A_dBsm','B_dBsm','change_dB']])
    rows=[]
    for (stage,k),values in d.groupby(['stage','method'],sort=False):
        z=tab[fields].copy()
        z['method']=k;z['stage']=stage
        for c in 'AB':
            v=values[values.case==c].reset_index(drop=True)
            pd.testing.assert_frame_equal(v[KEY],z[KEY])
            for l,r in zip(REF,['F871','S24','fit16','fit24']):
                np.testing.assert_allclose(v[l+'_dBsm'],z[r+'_'+c+'_dBsm'],atol=1.e-9,rtol=0)
            z[c+'_dBsm']=v.level_dBsm
            z[c+'_error_dB']=v.delta_dB
            z[c+'_four_range']=v.four_range_dB
            z[c+'_root']=v.F871_r18
        z['change_dB']=z.B_dBsm-z.A_dBsm
        z['delta_dB']=z.change_dB-z.F871_change_dB
        z['over3']=z.delta_dB.abs()>3
        z['right']=z.change_dB*z.F871_change_dB>0
        z['clear']=z.change_dB.abs()>.5
        z['levels_pass']=(z.A_error_dB.abs()<=3)&(z.B_error_dB.abs()<=3)
        z['pass_wrong']=z.levels_pass&~z.right
        for k0 in ['S24','fit16','fit24']:
            assert ((z.right==(z.change_dB*z[k0+'_change_dB']>0))|~z.four_eligible).all()
        rows.append(z)
    return pd.concat(rows,ignore_index=True)

def ranks(p,extra):
    frames=[]
    for name in ['all']+SELS:
        v=p if name=='all' else p[p[name]]
        q=v.groupby(['stage','method','region']+extra,sort=False).agg(n=('right','size'),right=('right','sum'),
            clear=('clear','sum'),over3=('over3','sum'),pass_wrong=('pass_wrong','sum'),
            max_dB=('delta_dB',lambda y:y.abs().max())).reset_index()
        q['selection']=name;frames.append(q)
    return pd.concat(frames,ignore_index=True)

def stage_tests(p,stages):
    # Same numerical settings on A and B versus every cross-setting combination.
    frames=[]
    for k in METHODS:
        xs=[p[(p.method==k)&(p.stage==s)].reset_index(drop=True) for s in stages]
        v=xs[-1].copy()
        f=v.F871_change_dB.to_numpy()
        a,b=[np.stack([x[c+'_dBsm'] for x in xs]) for c in 'AB']
        y=b-a
        v['old_change_dB']=y[0]
        v['change_shift_dB']=y[-1]-y[0]
        v['right_gain']=~xs[0].right&v.right
        v['right_loss']=xs[0].right&~v.right
        v['gain']=xs[0].over3&~v.over3;v['loss']=~xs[0].over3&v.over3
        v['A_spread']=np.ptp(a,axis=0);v['B_spread']=np.ptp(b,axis=0)
        v['change_spread']=np.ptp(y,axis=0)
        v['sign_flip']=(y.min(0)<=0)&(y.max(0)>=0)
        v['every_right']=(y*f>0).all(axis=0)
        v['every_pass']=(abs(y-f)<=3).all(axis=0)
        v['agreement']=(y.min(0)>.5)|(y.max(0)<-.5)
        v['close']=v.agreement&(v.A_spread<=.5)&(v.B_spread<=.5)
        v['close_wrong']=v.close&~v.right
        v['close_miss']=v.close&v.over3
        lo=b.min(0)-a.max(0);hi=b.max(0)-a.min(0)
        v['low_trial_dB']=lo;v['high_trial_dB']=hi
        v['all_combinations_right']=(lo*f>0)&(hi*f>0)
        v['all_combinations_pass']=(abs(lo-f)<=3)&(abs(hi-f)<=3)
        v['both_envelopes']=(hi-v.four_low_dB<=3)&(v.four_high_dB-lo<=3)
        v['both_directions']=((hi<-.5)&(v.four_high_dB<-.5))|((lo>.5)&(v.four_low_dB>.5))
        frames.append(v)
    return pd.concat(frames,ignore_index=True)

def robustness(q):
    out=[]
    cols='sign_flip every_right every_pass right_gain right_loss gain loss agreement close close_wrong close_miss all_combinations_right all_combinations_pass both_envelopes both_directions'.split()
    for f in ['all']+SELS:
        x=q if f=='all' else q[q[f]]
        for reg in ['both','broadside','oblique']:
            v=x if reg=='both' else x[x.region==reg]
            g=v.groupby('method',sort=False)
            r=g[cols].sum()
            r.insert(0,'n',g.size())
            r['max_shift']=g.change_spread.max()
            out.append(r.reset_index().assign(region=reg,selection=f))
    return pd.concat(out,ignore_index=True)

def levels_screen(d):
    out=[]
    for (c,k),v in d.groupby(['case','method'],sort=False):
        a=np.stack([g.level_dBsm for _,g in v.groupby('stage',sort=False)])
        z=v[v.stage==v.stage.iloc[-1]].copy()
        z['base_dBsm']=a[0];z['trial_range_dB']=np.ptp(a,axis=0)
        z['close']=z.trial_range_dB<=.5
        z['close_miss']=z.close&z.over3
        z['close_all_miss']=z.close&z.four_miss
        z['miss_any']=(np.abs(a-z.ref_dBsm.to_numpy())>3).any(axis=0)
        out.append(z)
    return pd.concat(out,ignore_index=True)

def gains(d,t):
    result=[]
    for (c,stage,k),q in d.groupby(['case','stage','method'],sort=False):
        y=q.over3.to_numpy()
        for b in ['po','option','T12']:
            a=(t[b+'_'+c+'_dBsm'].to_numpy() if b in ['po','option'] else
               d[(d.case==c)&(d.stage==stage)&(d.method==b)].level_dBsm.to_numpy())
            x=abs(a-q.ref_dBsm.to_numpy())>3
            result.append(dict(case=c,stage=stage,method=k,against=b,initial=x.sum(),final=y.sum(),
                gain=(x&~y).sum(),loss=(~x&y).sum()))
    return pd.DataFrame(result)

def joint(p,stages):
    """Keep the two previously selected bases together. No reference in the screen."""
    blocks=[p[(p.stage==s)&(p.method==m)].reset_index(drop=True) for s in stages for m in ['T12','G12']]
    first=blocks[0]
    fields=KEY+['GHz','region','depth_dB','depth_bin','A_depth_dB','four_low_dB','four_high_dB']+SELS
    out=first[fields+['F871_A_dBsm','F871_B_dBsm','F871_change_dB']].copy()
    for x in blocks:
        pd.testing.assert_frame_equal(x[fields],first[fields])
    a,b=[np.stack([x[c+'_dBsm'] for x in blocks]) for c in 'AB']
    f=first.F871_change_dB.to_numpy()
    d=b-a
    lo=b.min(0)-a.max(0);hi=b.max(0)-a.min(0)
    out['A_span']=np.ptp(a,axis=0);out['B_span']=np.ptp(b,axis=0)
    out['change_span']=np.ptp(d,axis=0)
    out['min_matched']=d.min(0);out['max_matched']=d.max(0)
    out['min_cross']=lo;out['max_cross']=hi
    out['all_right']=(d*f>0).all(0)
    out['change_pass']=(abs(d-f)<=3).all(0)
    out['level_pass']=(abs(a-first.F871_A_dBsm.to_numpy())<=3).all(0)&(abs(b-first.F871_B_dBsm.to_numpy())<=3).all(0)
    out['cross_pass']=(abs(hi-f)<=3)&(abs(lo-f)<=3)
    out['cross_control']=(hi-first.four_low_dB<=3)&(first.four_high_dB-lo<=3)
    out['same']=(d.min(0)>.5)|(d.max(0)<-.5)
    out['same_close']=out.same&(out.A_span<=.5)&(out.B_span<=.5)
    out['cross_signal']=(hi<-.5)|(lo>.5)
    out['cross_right']=(hi*f>0)&(lo*f>0)
    out['cross_control_right']=((hi<-.5)&(first.four_high_dB<-.5))|((lo>.5)&(first.four_low_dB>.5))
    return out

def joint_counts(v):
    count=[]
    for flag in ['all']+SELS:
        w=v if flag=='all' else v[v[flag]]
        for reg in ['both','oblique','broadside']:
            u=w if reg=='both' else w[w.region==reg]
            for name in ['unfiltered','same','same_close','cross_signal']:
                x=u if name=='unfiltered' else u[u[name]]
                count.append(dict(selection=flag,region=reg,screen=name,n=len(u),accepted=len(x),
                    wrong=(~x.all_right).sum(),change_miss=(~x.change_pass).sum(),
                    level_miss=(~x.level_pass).sum(),cross_wrong=(~x.cross_right).sum(),
                    cross_miss=(~x.cross_pass).sum(),all16_miss=(~x.cross_control).sum(),
                    all16_direction=x.cross_control_right.sum()))
    return pd.DataFrame(count)

def run(folder,stages,make):
    lev=[];moves=[];timing=[]
    for case in 'AB':
        data,d,t=get(case,stages)
        lev.append(d);timing.append(t)
        moves.append(compare(case,data,d))
    d,m,t=(pd.concat(x,ignore_index=True) for x in (lev,moves,timing))
    tab=reference()
    p=pairs(d,tab)
    prior=pd.read_csv(R16/'R5/paired.csv.gz')
    prior=prior[prior.method.isin(METHODS)].reset_index(drop=True)
    stored=p[p.stage=='base'].reset_index(drop=True)
    for key in KEY+['method','right','over3']+SELS:np.testing.assert_array_equal(prior[key],stored[key])
    np.testing.assert_allclose(prior.change_dB,stored.change_dB,atol=1.e-9,rtol=0)
    x=stage_tests(p,stages)
    z=levels_screen(d)
    s=pd.concat([sensitivity(g).assign(stage=name) for name,g in p.groupby('stage',sort=False)],ignore_index=True)
    selected=[]
    for label in ['all','span_ok','four']:
        v=d if label=='all' else d[d[label]]
        selected.append(group(v,['case','stage','method'],'level').assign(selection=label))
    j=joint(p,stages)
    tables={'joint.csv.gz':j,'joint_counts.csv':joint_counts(j),'levels.csv.gz':d,'changes.csv.gz':m,'timing.csv':t,'paired.csv.gz':p,'gains.csv':gains(d,tab),
        'selected.csv':pd.concat(selected,ignore_index=True),'sensitivity.csv':s,'design_spread.csv.gz':x,
        'robustness.csv':robustness(x),'level_spread.csv.gz':z}
    for suffix,extra in [('',[]),('_cuts',['el_deg','pol']),('_depth',['bin_dB'])]:
        tables['level'+suffix+'.csv']=group(d,['case','stage','method']+extra,'level')
        tables['step'+suffix+'.csv']=group(m,['case','first','second','method']+extra,'step')
        tables['rank'+suffix+'.csv']=ranks(p,['depth_bin'] if suffix=='_depth' else extra)
        tables['spread'+suffix+'.csv']=z.groupby(['case','method']+extra,sort=False).agg(
            n=('close','size'),close=('close','sum'),close_miss=('close_miss','sum'),
            close_all_miss=('close_all_miss','sum'),miss_any=('miss_any','sum'),
            peak=('trial_range_dB','max'),median=('trial_range_dB','median')).reset_index()
    for name,frame in tables.items():save(folder,name,frame,make)
    if make:
        from plots17 import draw_all
        draw_all(folder,d,m,p,stages)
    print('Verified',len(d),'levels,',len(m),'integration changes,',len(p),'design changes and all Round 16 selection masks.')
