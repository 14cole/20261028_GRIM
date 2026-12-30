"""Score the tab on the second full-size drawing with matched controls on A and B."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from drawing import HERE,R12,make,physical,direct_check,whole
sys.path.insert(0,str(R12/'R2'))
import analyze as a

ROOT=HERE.parents[1]
A_FIELDS={'F871':R12/'R2/n56.npz','S24':R12/'R7/span24.npz','H871':R12/'R6/order.npz'}
CONTROLS=['F871','S24']
FIELDS=['amp','bare','increment']
LABEL={'amp':'Complete','bare':'Bare','increment':'Fin increment'}
K=['az_deg','el_deg','pol']
COST=['cpu_s','wall_s','peak_MiB']
METHODS=['po','option']

def field(x,b):
    assert x.shape==b.shape==(72,3,2)
    assert np.isfinite(x).all() and np.isfinite(b).all()
    return dict(amp=x,bare=b,increment=x-b)

def reference(case,name):
    path=A_FIELDS[name] if case=='A' else HERE/f'{name}.npz'
    d=a.field(path,False)
    np.testing.assert_array_equal(d['az'],a.AZ)
    np.testing.assert_array_equal(d['el'],a.EL)
    np.testing.assert_array_equal(d['rule'],[3,5,8] if name=='H871' else [2,4,6])
    assert d['case']==('full' if case=='A' else 'swept') and d['drive_order']==4
    assert d['intervals']==871 and d['root_count']==32 and d['target_n']==56 and d['M']==96
    assert d['frozen']==68 and d['span_cells']==(24 if name=='S24' else 16)
    assert d['diag'][:,1].max()<1.e-7 and d['symmetry'].max()<1.e-7
    assert d['ranks'][:,2].max()<5.e-10 and not d['compact']
    np.testing.assert_array_equal(np.sort(d['ranks'][:,0]),np.arange(96))
    np.testing.assert_allclose(d['bare'],a.tiles(d['bare_modes'].sum(0)),rtol=0,atol=1.e-11)
    np.testing.assert_allclose(d['increment'],a.tiles(d['sector'].sum(0).reshape(18,3,2)),rtol=0,atol=1.e-11)
    for j in range(4):
        np.testing.assert_allclose(d['sector'][j].reshape(18,3,2),
            d['arm_terms'][j]+d['wall_terms'][(-j)%4::4].sum(0),atol=1.e-11)
    if case=='B':
        model=make(s=int(d['span_cells']))
        for k,v in model[-1].items():np.testing.assert_allclose(d[k],v,atol=1.e-11)
        _,_,ids,_,stats=physical(model)
        assert stats['trace_edges']==264 and stats['physical_edges']==d['unknowns']
        np.testing.assert_array_equal(d['root_ids'],ids)
        assert d['roots'].shape==(4,66,108)
        trace=model[3][-66:]
        values=trace[trace!=0]
        order=np.argsort(abs(values))
        np.testing.assert_array_equal(abs(values[order])-1,d['root_ids'])
        d['trace']=(model[2][-66:][order],np.sign(values[order]),np.nonzero(trace)[1][order])
        assert d['disk_bytes']==16*(49*1741**2+96*1741*int(abs(model[3]).max()))
    return d

def load(case):
    data={name:reference(case,name) for name in CONTROLS}
    np.testing.assert_array_equal(data['S24']['bare'],data['F871']['bare'])
    if case=='B':
        for i,j in zip(data['F871']['trace'],data['S24']['trace']):np.testing.assert_array_equal(i,j)
    cost=[]
    for name,d in data.items():
        cost.append(dict(method=name,**{k:d[k].item() for k in COST+['panels','unknowns','disk_bytes']},
            max_condition=d['diag'][:,0].max(),max_residual=d['diag'][:,1].max(),
            max_probe=d['ranks'][:,2].max(),max_symmetry=d['symmetry'].max()))
    if case=='A':
        folder=ROOT/'PO_REVIEW_8/R2'
        with np.load(folder/'parts.npz') as z:
            p=z['po'][:,:,2];b=z['alone'][:,:,2];g=z['ghost'][:,:,2]
        with np.load(folder/'po_3.npz') as q:np.testing.assert_allclose(p,q['amp'][:,:,2],rtol=0,atol=2.e-12)
        with np.load(folder/'option_3.npz') as q:h=q['amp'][:,:,2]
    else:
        for key in METHODS:
            with np.load(HERE/f'{key}.npz') as z:
                np.testing.assert_array_equal(z['az'],a.AZ)
                np.testing.assert_array_equal(z['el'],a.EL)
                assert z['triangles']==15072 and z['GHz']==10 and z['warnings']=='[]'
                cost.append(dict(method=key,triangles=15072,**{k:z[k].item() for k in COST}))
                if key=='po':p=z['amp']
                else:
                    h=z['amp'];b=z['alone'];g=z['ghost']
                    np.testing.assert_allclose(p,z['po'],rtol=0,atol=2.e-12)
    np.testing.assert_allclose(h,p-b+g,rtol=0,atol=2.e-12)
    data.update(po=field(p,b),option=field(h,g))
    np.testing.assert_allclose(data['po']['increment'],data['option']['increment'],rtol=0,atol=2.e-12)
    return data,pd.DataFrame(cost)

def table(case,data):
    pieces=[]
    for key in FIELDS:
        d=pd.DataFrame(dict(GHz=10,case=case,field=key,**{k:v.ravel() for k,v in zip(K,a.CUT)}))
        d['region']=np.where(d.el_deg==0,'broadside','oblique')
        z=data['F871'][key]
        ref=a.db(z)
        d['depth_dB']=(ref.max(0)-ref).ravel()
        d['depth_bin']=10*(d.depth_dB//10)
        samples=np.stack([data[t][key] for t in CONTROLS])
        d['range_dB']=np.ptp(a.db(samples),axis=0).ravel()
        d['max_phase_deg']=np.max(abs(a.phase(samples,z)),axis=0).ravel()
        d['max_relative']=np.max(abs(samples/z-1),axis=0).ravel()
        d['stable']=d.range_dB<=.5
        for name in CONTROLS+METHODS:
            x=data[name][key]
            d[name+'_dBsm']=a.db(x).ravel()
            d[name+'_dB']=(a.db(x)-ref).ravel()
            d[name+'_phase_deg']=a.phase(x,z).ravel()
            d[name+'_shift_mm']=(1000*abs(x-z)).ravel()
            d[name+'_quarter_dB']=(a.db(np.roll(x,-18,axis=0))-a.db(x)).ravel()
            d[name+'_miss']=abs(d[name+'_dB'])>3
        for name in METHODS:
            err=a.db(data[name][key])-a.db(samples)
            outside=abs(err)>3
            d[name+'_miss_all']=outside.all(0).ravel()
            d[name+'_switch']=(outside.any(0)&~outside.all(0)).ravel()
        d['gained_all']=d.po_miss_all&~d.option_miss&~d.option_switch
        d['lost_all']=d.option_miss_all&~d.po_miss&~d.po_switch
        d['gained']=d.po_miss&~d.option_miss
        d['lost']=~d.po_miss&d.option_miss
        pieces.append(d)
    total=pieces[0].stable
    joint=np.logical_and.reduce([d.stable.to_numpy() for d in pieces])
    amplitude=np.logical_and.reduce([d.max_relative.to_numpy()<=1-10**(-.5/20) for d in pieces])
    for d in pieces:
        d['total_stable']=total
        d['joint']=joint
        d['amplitude']=amplitude
        d['both']=joint&amplitude
    return pd.concat(pieces,ignore_index=True)

def summarize(t,by):
    rows=[]
    for idx,g in t.groupby(['case','field']+by):
        for flag in ['all','total_stable','joint','both']:
            q=g if flag=='all' else g[g[flag]]
            row=dict(zip(['case','field']+by,idx))
            row.update(selection=flag,n=len(q),half=q.stable.sum(),over3=(q.range_dB>3).sum(),
                       max_range_dB=q.range_dB.max(),max_phase_deg=q.max_phase_deg.max())
            for k in ['po_miss','option_miss','po_miss_all','option_miss_all','po_switch','option_switch','gained','lost','gained_all','lost_all']:
                row[k]=q[k].sum()
            for k in METHODS:
                row[k+'_max_dB']=q[k+'_dB'].abs().max()
                row[k+'_quarter_dB']=q[k+'_quarter_dB'].abs().max()
            assert row['po_miss']-row['option_miss']==row['gained']-row['lost']
            rows.append(row)
    return pd.DataFrame(rows)

def paired(x,y):
    # The design difference is a difference of levels, in dB.
    d=y[K+['GHz','region','field','depth_dB','depth_bin']].copy()
    pd.testing.assert_frame_equal(x[K+['field']],y[K+['field']])
    for name in CONTROLS+METHODS:
        for case,q in [('A',x),('B',y)]:d[name+'_'+case+'_dBsm']=q[name+'_dBsm']
        d[name+'_change_dB']=y[name+'_dBsm']-x[name+'_dBsm']
    lo=d[[n+'_change_dB' for n in CONTROLS]].min(1)
    hi=d[[n+'_change_dB' for n in CONTROLS]].max(1)
    d['paired_range_dB']=hi-lo
    d['both_stable']=x.stable&y.stable
    d['both_joint']=x.joint&y.joint
    d['consistent_sign']=(lo>.5)|(hi<-.5)
    d['eligible']=d.consistent_sign&d.both_stable
    # Stress the design comparison with the historical A controls. Allow
    # every combination of the two B and six A calculations point by point.
    hist=pd.read_csv(R12/'R8/controls.csv')
    keys=['F641','F756','F871','A905','H871','S24']
    h=d[K].merge(hist,on=K,validate='many_to_one',sort=False)
    assert len(h)==len(d) and h.joint.sum()==3*168
    for field in FIELDS:
        take=d.field==field
        a_controls=h.loc[take,[k+'_'+field+'_dBsm' for k in keys]]
        b_controls=d.loc[take,[k+'_B_dBsm' for k in CONTROLS]]
        np.testing.assert_allclose(a_controls['F871_'+field+'_dBsm'],d.loc[take,'F871_A_dBsm'],atol=1.e-9)
        d.loc[take,'envelope_low_dB']=b_controls.min(1)-a_controls.max(1)
        d.loc[take,'envelope_high_dB']=b_controls.max(1)-a_controls.min(1)
    certain=(d.envelope_low_dB>.5)|(d.envelope_high_dB<-.5)
    d['historical_joint']=certain&d.both_joint&h.joint
    d['historical_complex']=d.historical_joint&h.both&y.both
    assert not (d.historical_joint&~d.eligible).any()
    for k in METHODS:
        d[k+'_error_dB']=d[k+'_change_dB']-d.F871_change_dB
        d[k+'_right']=d[k+'_change_dB']*d.F871_change_dB>0
    return d

def rankings(p):
    rows=[]
    for (field,region),g in p.groupby(['field','region']):
        for flag in ['eligible','both_joint','historical_joint','historical_complex']:
            q=g[g.eligible&g[flag]]
            rows.append(dict(field=field,region=region,selection=flag,total=len(g),n=len(q),
                po_right=q.po_right.sum(),option_right=q.option_right.sum(),
                po_over3=(abs(q.po_error_dB)>3).sum(),option_over3=(abs(q.option_error_dB)>3).sum(),
                max_range_dB=q.paired_range_dB.max()))
    return pd.DataFrame(rows)

def correction(data):
    # The tab option is untouched. Recheck only the R6 plain PO trial.
    d=pd.DataFrame(dict(GHz=10,**{k:v.ravel() for k,v in zip(K,a.CUT)}))
    with np.load(HERE.parent/'R6/B_trial.npz') as z:
        np.testing.assert_array_equal(z['GHz'],[3,5,10])
        v=z['amp'][:,:,2]
    d['before_dBsm']=a.db(data['po']['amp']).ravel()
    d['after_dBsm']=a.db(v).ravel()
    for name in CONTROLS:
        ref=a.db(data[name]['amp'])
        d[name+'_dBsm']=ref.ravel()
        d[name+'_depth_dB']=(ref.max(0)-ref).ravel()
        for t in ['before','after']:
            d[name+'_'+t+'_dB']=d[t+'_dBsm']-d[name+'_dBsm']
        b=d[name+'_before_dB'].abs()>3
        k=d[name+'_after_dB'].abs()>3
        d[name+'_gain']=b&~k
        d[name+'_loss']=~b&k
    d['range_dB']=abs(d.F871_dBsm-d.S24_dBsm)
    assert d.F871_gain.sum()==2 and d.F871_loss.sum()==0
    return d

def run(draw):
    with np.load(HERE/'compact.npz') as z:direct_check(z)
    screens=[];spans=[]
    for case in ['A','B']:
        data,cost=load(case)
        screens.append(table(case,data))
        span=a.shifts('F871','S24',data['F871'],data['S24'])
        span['case']=case
        span['region']=np.where(span.el_deg==0,'broadside','oblique')
        np.testing.assert_allclose(span.amp_mm,span.increment_mm,atol=1.e-10,rtol=0)
        spans.append(span)
        if case=='A':
            bare=data['F871']['bare']
        else:
            np.testing.assert_allclose(data['F871']['bare'],bare,atol=1.e-12,rtol=0)
    t=pd.concat(screens,ignore_index=True)
    delta=pd.concat(spans,ignore_index=True)
    p=paired(*screens)
    for fn,v in [('levels.csv.gz',t),('summary.csv',summarize(t,[])),('cuts.csv',summarize(t,['el_deg','pol'])),
            ('depth.csv',summarize(t,['depth_bin'])),('regions.csv',summarize(t,['region'])),
            ('ranking.csv',rankings(p)),('changes.csv.gz',p),('timing.csv',cost),('correction.csv',correction(data)),
            ('span.csv.gz',delta),('span_summary.csv',a.groups(delta,['case','region']))]:
        a.saved(HERE,fn,v,draw)
    if draw:
        for field in FIELDS:
            keys=(['po','option'] if field!='increment' else ['po'])+CONTROLS[1:]+['F871']
            names={'po':'Tab PO','option':'Tab GHOST option'}
            a.plot(HERE/(field+'.png'),[names.get(k,k) for k in keys],[data[k] for k in keys],field,'B, '+LABEL[field])
        from charts import plot
        plot(p)
    print('Verified B and A controls and tab decompositions,',len(t),'sample rows and',len(p),'paired changes.')
if __name__=='__main__':run('generate' in sys.argv[1:])
