"""Audit physical geometry and compare two hulls with identical fin meshes."""
import sys
import numpy as np
import pandas as pd
from hull import HERE,b,make,geometry,whole
sys.path.insert(0,str(b.R12/'R2'))
import analyze as a

GRID=['F871','S24']
DRAWS=['A','B']
OLD={'A':[b.R12/'R2/n56.npz',b.R12/'R7/span24.npz'],
     'B':[b.HERE/(name+'.npz') for name in GRID]}
LOOK=['az_deg','el_deg','pol']
FIELDS=['amp','increment','bare']

def verify(case,grid):
    short=grid=='compact'
    d=a.field(HERE/f'{case}_{grid}.npz',False)
    assert d['case']==case and d['grid']==grid and d['nose']=='cone'
    assert d['drive_order']==4 and bool(d['compact'])==short
    np.testing.assert_array_equal(d['rule'],[2,4,6])
    np.testing.assert_array_equal(d['az'],a.AZ)
    np.testing.assert_array_equal(d['el'],a.EL)
    model=make(case,2,2,2,True) if short else make(case,32,16 if grid=='F871' else 24,56,False)
    for key,value in model[-1].items():np.testing.assert_allclose(d[key],value,atol=1.e-12,rtol=1.e-12)
    np.testing.assert_allclose(d['meridian'],model[0][0,:,[0,3]],atol=1.e-14,rtol=0)
    _,_,ids,_,stats=(geometry.physical if case=='A' else b.physical)(model)
    assert stats['trace_edges']==(24 if short else 264)
    assert stats['physical_edges']==d['unknowns'] and stats['physical_panels']==d['panels']
    assert stats['euler']==2 and stats['holes']==4*d['n']
    np.testing.assert_array_equal(d['root_ids'],ids)
    assert d['roots'].shape==(4,len(ids),108)
    m=2*int(d['intervals'])-1
    assert d['disk_bytes']==16*(49*m**2+96*m*int(abs(model[3]).max()))
    np.testing.assert_array_equal(np.sort(d['ranks'][:,0]),np.arange(96))
    assert d['ranks'][:,2].max()<5.e-10 and d['diag'][:,1].max()<1.e-7
    assert d['symmetry'].max()<1.e-7 and np.isfinite(d['roots']).all()
    for key in FIELDS:
        assert d[key].shape==(72,3,2) and np.isfinite(d[key]).all()
        np.testing.assert_array_equal(d[key],a.tiles(d[key][:18]))
    np.testing.assert_allclose(d['bare'],a.tiles(d['bare_modes'].sum(0)),rtol=0,atol=1.e-11)
    np.testing.assert_allclose(d['increment'],a.tiles(d['sector'].sum(0).reshape(18,3,2)),rtol=0,atol=1.e-11)
    for j in range(4):
        np.testing.assert_allclose(d['sector'][j].reshape(18,3,2),
            d['arm_terms'][j]+d['wall_terms'][(-j)%4::4].sum(0),atol=1.e-11)
    if short:
        b.direct_check(d)
    else:
        # New span panels renumber the arm fluxes. Compare physical locations,
        # adjacent sides and orientations after sorting by each grid's own IDs.
        trace=model[3][-66:]
        labels=trace[trace!=0]
        order=np.argsort(abs(labels))
        np.testing.assert_array_equal(abs(labels[order])-1,ids)
        d['trace']=(model[2][-66:][order],np.nonzero(trace)[1][order],np.sign(labels[order]))
    return d

def inputs(case):
    old=[a.field(f,False) for f in OLD[case]]
    new=[verify(case,key) for key in GRID]
    for ref,current in zip(old,new):
        for k in ['n','M','intervals','span','frozen','root_ids','panels','unknowns','az','el','rule','GHz']:
            np.testing.assert_array_equal(ref[k],current[k])
    for x,y in (old,new):
        np.testing.assert_array_equal(x['bare'],y['bare'])
    for x,y in zip(new[0]['trace'],new[1]['trace']):np.testing.assert_array_equal(x,y)
    # The last term is a test of the complex partition, with no refitting.
    held=[dict(amp=q['bare']+p['increment']) for p,q in zip(old,new)]
    for p,q,h in zip(old,new,held):
        np.testing.assert_allclose(h['amp']-q['amp'],p['increment']-q['increment'],atol=1.e-12)
    return dict(cone=new,ogive=old,held=held)

def audit(case,data):
    rows=[]
    for grid,q in zip(GRID,data['cone']):
        rows.append(dict(case=case,grid=grid,**{k:q[k].item() for k in
                         ['cpu_s','wall_s','peak_MiB','disk_bytes','panels','unknowns','root_edges']},
                         max_condition=q['diag'][:,0].max(),worst_shell_mode=q['diag'][:49,0].argmax(),
                         order6_condition=q['diag'][6,0],max_residual=q['diag'][:,1].max(),
                         max_probe=q['ranks'][:,2].max(),max_symmetry=q['symmetry'].max()))
    return rows

def compact(case):
    q=verify(case,'compact')
    row=dict(case=case,panels=int(q['panels']),currents=int(q['unknowns']),trace=int(q['root_edges']))
    for field,control in [('amp','direct_total'),('bare','direct_bare'),('roots','direct_roots')]:
        row[field+'_relative']=whole.relative(q[field],q[control])
        if field!='roots':
            row[field+'_max_dB']=abs(a.db(q[field])-a.db(q[control])).max()
    return row

def basis():
    q=pd.DataFrame(dict(GHz=10,**{k:v.ravel() for k,v in zip(LOOK,a.CUT)}))
    q['region']=np.where(q.el_deg==0,'broadside','oblique')
    return q

def levels(case,data):
    rows=[]
    for key in FIELDS:
        q=basis()
        q['case']=case
        q['field']=key
        c=data['cone'][0][key]
        peak=a.db(c).max(0)
        q['depth_dB']=(peak-a.db(c)).ravel()
        q['depth_bin']=10*(q.depth_dB//10)
        for hull,pair in data.items():
            if hull=='held' and key!='amp':continue
            x,y=[v[key] for v in pair]
            q[hull+'_span_dB']=(a.db(y)-a.db(x)).ravel()
            q[hull+'_span_phase_deg']=a.phase(y,x).ravel()
            q[hull+'_span_relative']=abs(y/x-1).ravel()
            q[hull+'_stable']=q[hull+'_span_dB'].abs()<=.5
            for g,z,ref in zip(GRID,[x,y],data['cone']):
                r=ref[key]
                name=hull+'_'+g
                q[name+'_dBsm']=a.db(z).ravel()
                q[name+'_dB']=(a.db(z)-a.db(r)).ravel()
                q[name+'_phase_deg']=a.phase(z,r).ravel()
                q[name+'_mm']=(1000*abs(z-r)).ravel()
        if key=='amp':
            for hull in ['cone','ogive']:
                for g,z in zip(GRID,data[hull]):
                    q[hull+'_'+g+'_increment_to_bare_deg']=a.phase(z['increment'],z['bare']).ravel()
        rows.append(q)
    for hull in ['ogive','cone']:
        joint=np.logical_and.reduce([q[hull+'_stable'] for q in rows])
        phasor=np.logical_and.reduce([q[hull+'_span_relative']<=1-10**(-.5/20) for q in rows])
        for q in rows:
            q[hull+'_joint']=joint
            q[hull+'_complex']=phasor
    return pd.concat(rows,ignore_index=True)

def grouped(data,keys):
    out=[]
    for idx,q in data.groupby(['case','field']+keys):
        r=dict(zip(['case','field']+keys,idx))
        r.update(n=len(q),cone_joint=q.cone_joint.sum(),cone_complex=q.cone_complex.sum())
        for h in ['cone','ogive']:
            e=q[h+'_span_dB'].abs()
            r[h+'_span_over_half']=(e>.5).sum()
            r[h+'_span_over3']=(e>3).sum()
            r[h+'_span_max_dB']=e.max()
        for h in (['ogive','held'] if r['field']=='amp' else ['ogive']):
            v=q[h+'_F871_dB'].abs()
            w=q[h+'_S24_dB'].abs()
            r[h+'_over3']=(v>3).sum()
            r[h+'_over3_both']=((v>3)&(w>3)).sum()
            r[h+'_max_dB']=v.max()
        if r['field']=='amp':
            stable=q.cone_stable&q.ogive_stable
            r['matched']=stable.sum()
            r['held_over3_matched']=(stable&(q.held_F871_dB.abs()>3)).sum()
            r['held_gain']=((q.ogive_F871_dB.abs()>3)&(q.held_F871_dB.abs()<=3)).sum()
            r['held_loss']=((q.ogive_F871_dB.abs()<=3)&(q.held_F871_dB.abs()>3)).sum()
        out.append(r)
    return pd.DataFrame(out)

def paired(data):
    # Same index throughout, with the sign always read as B minus A.
    x,y=[data[(data['case']==c)&(data.field=='amp')].reset_index(drop=True) for c in DRAWS]
    pd.testing.assert_frame_equal(x[LOOK],y[LOOK])
    d=y[['GHz',*LOOK,'region','depth_dB','depth_bin']].copy()
    for h in ['cone','ogive','held']:
        for g in GRID:
            t=h+'_'+g
            for case,q in zip(DRAWS,[x,y]):d[t+'_'+case+'_dBsm']=q[t+'_dBsm']
            d[t+'_change_dB']=y[t+'_dBsm']-x[t+'_dBsm']
            if h!='cone':
                d[t+'_departure_dB']=d[t+'_change_dB']-d['cone_'+g+'_change_dB']
        d[h+'_span_dB']=d[h+'_S24_change_dB']-d[h+'_F871_change_dB']
        changes=d[[h+'_'+g+'_change_dB' for g in GRID]]
        clear=(changes.min(1)>.5)|(changes.max(1)<-.5)
        d[h+'_eligible']=clear&x[h+'_stable']&y[h+'_stable']
        if h!='held':
            # Requiring all four matched and unmatched combinations is stricter.
            A=d[[h+'_'+g+'_A_dBsm' for g in GRID]]
            B=d[[h+'_'+g+'_B_dBsm' for g in GRID]]
            d[h+'_low_dB']=B.min(1)-A.max(1)
            d[h+'_high_dB']=B.max(1)-A.min(1)
            sure=(d[h+'_low_dB']>.5)|(d[h+'_high_dB']<-.5)
            d[h+'_robust']=sure&d[h+'_eligible']&x[h+'_joint']&y[h+'_joint']&x[h+'_complex']&y[h+'_complex']
        if h!='cone':
            d[h+'_opposite']=d[h+'_F871_change_dB']*d.cone_F871_change_dB<0
    d['flip_both']=d.ogive_opposite&(d.ogive_S24_change_dB*d.cone_S24_change_dB<0)&(
        d.ogive_F871_change_dB*d.ogive_S24_change_dB>0)
    d['common']=d.cone_eligible&d.ogive_eligible
    d['robust']=d.cone_robust&d.ogive_robust
    assert not (d.robust&~d.common).any()
    prior=pd.read_csv(HERE.parents[1]/'PO_REVIEW_13/R8/change.csv')
    pd.testing.assert_frame_equal(d[LOOK],prior[LOOK])
    np.testing.assert_array_equal(d.ogive_eligible,prior.eligible)
    for g in GRID:
        np.testing.assert_allclose(d['ogive_'+g+'_change_dB'],prior[g+'_change_dB'],rtol=0,atol=1.e-11)
    d['wider']=d.robust&prior.eight_joint
    assert d.loc[d.region=='oblique','ogive_eligible'].sum()==188
    return d

def changes(data,keys):
    out=[]
    for idx,d in data.groupby(['region']+keys):
        if not isinstance(idx,tuple):idx=(idx,)
        for flag in ['all','cone_eligible','common','robust','wider']:
            q=d if flag=='all' else d[d[flag]]
            r=dict(zip(['region']+keys,idx))
            r.update(selection=flag,n=len(q),distinct=len(q[q.az_deg<90]),flip_both=q.flip_both.sum(),
                     max_span_dB=q.cone_span_dB.abs().max(),span_over3=(q.cone_span_dB.abs()>3).sum())
            for h in ['ogive','held']:
                r[h+'_opposite']=q[h+'_opposite'].sum()
                r[h+'_over3']=(q[h+'_F871_departure_dB'].abs()>3).sum()
                r[h+'_max_dB']=q[h+'_F871_departure_dB'].abs().max()
            out.append(r)
    return pd.DataFrame(out)

def run(draw):
    data={c:inputs(c) for c in DRAWS}
    for h in ['cone','ogive']:
        np.testing.assert_allclose(data['A'][h][0]['bare'],data['B'][h][0]['bare'],atol=1.e-12,rtol=0)
    raw=pd.concat([levels(c,data[c]) for c in DRAWS],ignore_index=True)
    pairs=paired(raw)
    sizes=pd.DataFrame(sum([audit(c,data[c]) for c in DRAWS],[]))
    direct=pd.DataFrame([compact(c) for c in DRAWS])
    for path,t in [('levels.csv.gz',raw),('summary.csv',grouped(raw,[])),('cuts.csv',grouped(raw,['el_deg','pol'])),
                   ('depth.csv',grouped(raw,['depth_bin'])),('paired.csv.gz',pairs),('changes.csv',changes(pairs,[])),
                   ('paired_depth.csv',changes(pairs,['depth_bin'])),('paired_cuts.csv',changes(pairs,['el_deg','pol'])),
                   ('timing.csv',sizes),('compact.csv',direct)]:
        a.saved(HERE,path,t,draw)
    if draw:
        from coneplots import plot,profile,phase_vectors
        profile(data)
        phase_vectors(data)
        for case in DRAWS:
            plot(raw[(raw['case']==case)&(raw.field=='amp')],case)
            plot(raw[(raw['case']==case)&(raw.field=='increment')],case+'_increment',True)
        plot(raw[(raw['case']=='A')&(raw.field=='bare')],'bare',True)
        plot(pairs,'change',change=True)
    print('Verified cone meshes and decompositions, two direct replays,',len(raw),'level and',len(pairs),'design comparisons.')
if __name__=='__main__':run('generate' in sys.argv[1:])
