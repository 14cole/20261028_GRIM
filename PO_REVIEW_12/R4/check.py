"""Score archived 10 GHz candidates against the fixed-root meridian tests.

Conversion to dB is deliberately last. All fields use the aft center phase origin.
"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
R12=HERE.parent
ROOT=R12.parent
R8,R9,R10=(ROOT/f'PO_REVIEW_{i}' for i in (8,9,10))
AZ=np.arange(0.,360.,5.)
EL=np.array([-60.,0.,60.])
POL=['VV','HH']
SHAPE=(len(AZ),len(EL),len(POL))
# Retain the three finest fixed-root grids, in ascending order of body resolution.
GRIDS={'F641':40,'F756':48,'F871':56}
TRI={'T9':R9/'R2/wall/fields_6_10_16_s3_wall.npz',
     'F9':R9/'R2/fields_6_10_16_s3_reverse.npz',
     'T18':R10/'R2/fields_6_10_16_fin_0.npz',
     'F18':R10/'R2/fields_6_10_16_fin_1.npz'}
HISTORY={'C':R9/'R5/full_10_c.npz','D':R9/'R5/full_10_d.npz','Order':R9/'R5/full_10_q.npz',
         'Angle':R9/'R5/full_10_az.npz','Dense':R9/'R5/full_10_dense.npz',
         'Q15':R10/'R7/span_15.npz','Q20':R10/'R7/span_20.npz'}
SOURCES={**HISTORY,**{k:R12/'R2'/f'n{target}.npz' for k,target in GRIDS.items()}}
def db(a):
    assert np.isfinite(a).all() and np.min(abs(a))>0
    return 10*np.log10(4*np.pi*np.abs(a)**2)

def pack(z):
    return dict(cpu_s=float(z['cpu_s'].ravel()[-1]),wall_s=float(z['wall_s'].ravel()[-1]),
                peak_MiB=float(z['peak_MiB'].ravel()[-1]))

def quarter(a):
    assert a.shape==SHAPE and np.iscomplexobj(a)
    delta=np.max(abs(db(a)-np.roll(db(a),18,0)))
    assert delta<2.e-6
    return delta

def whole(label,path):
    with np.load(path) as z:
        assert z['case']=='full' and z['GHz']==10 and z['drive_order']==4
        np.testing.assert_array_equal(z['az'],AZ)
        np.testing.assert_array_equal(z['el'],EL)
        assert np.max(z['diag'][:,1])<1.e-7 and np.max(z['symmetry'])<1.e-7
        a,b=z['amp'],z['bare']
        sector=np.tile(z['sector'].sum(0).reshape(18,3,2),(4,1,1))
        np.testing.assert_allclose(a-b,sector,rtol=1.e-8,atol=2.e-11)
        meta={k:int(z[k]) for k in ['root_edges','panels','unknowns','span_cells','intervals','M','fin_panels_per_arm']}
        assert meta['unknowns']==2*meta['panels']-meta['M']
        if label in GRIDS or label=='Dense':
            n=527 if label=='Dense' else int(label[1:])
            assert meta['root_edges']==264 and meta['M']==96
            assert meta['span_cells']==16 and meta['fin_panels_per_arm']==1088
            assert meta['intervals']==n and meta['panels']==n*96+4*(1088-32)
            np.testing.assert_array_equal(z['rule'],[2,4,6])
        if label in GRIDS:
            assert int(z['target_n'])==GRIDS[label] and int(z['root_count'])==32 and int(z['frozen'])==68
            np.testing.assert_allclose(np.tile(z['arm_terms'].sum(0)+z['wall_terms'].sum(0),(4,1,1)),a-b,atol=1.e-11)
            meta['disk_bytes']=int(z['disk_bytes'])
        return a,b,dict(method=label,file=str(path.relative_to(ROOT)),**meta,**pack(z),symmetry_dB=quarter(a))

def load():
    ref={};bare={};cost=[]
    for name,path in SOURCES.items():
        ref[name],bare[name],t=whole(name,path)
        cost.append(t)
    fields={}
    for label in ['po','option']:
        path=R8/'R2'/f'{label}_3.npz'
        with np.load(path) as z:
            assert int(z['triangles'])==14752 and z['amp'].shape==(72,3,3,2)
            a=fields[label]=z['amp'][:,:,2]
            cost.append(dict(method=label,file=str(path.relative_to(ROOT)),triangles=14752,
                             **pack(z),symmetry_dB=quarter(a)))
    with np.load(R8/'R2/parts.npz') as z:
        tab_bare={'po':z['alone'][:,:,2],'option':z['ghost'][:,:,2]}
        np.testing.assert_allclose(fields['po'],z['po'][:,:,2],atol=2.e-12,rtol=0)
        np.testing.assert_allclose(fields['option']-tab_bare['option'],fields['po']-tab_bare['po'],
                                   atol=2.e-12,rtol=0)
    for label,path in TRI.items():
        with np.load(path) as z:
            np.testing.assert_array_equal(z['mode'],[32,40])
            np.testing.assert_allclose(z['seams'],[.2159,.0381],atol=1.e-12,rtol=0)
            assert int(z['meridian'])==733 and len(z['root_xyz'])==168
            assert int(z['triangles'])==(7632 if label.endswith('9') else 10656)
            assert max(z['residual'])<1.e-9
            a=fields[label]=z['amp'][-1]
            cost.append(dict(method=label,file=str(path.relative_to(ROOT)),triangles=int(z['triangles']),
                             root_edges=len(z['root_xyz']),unknowns=int(z['rows']),intervals=int(z['meridian']),
                             span_cells=int(label[1:]),**pack(z),symmetry_dB=quarter(a)))
    # Independent cross-check of data selection and frequency indexing.
    prev=pd.read_csv(R10/'R7/levels.csv')
    for name in fields:
        np.testing.assert_allclose(db(fields[name]).ravel(),prev[name+'_dBsm'],atol=1.e-10,rtol=0)
    historical=db(np.stack([ref[k] for k in HISTORY]))
    np.testing.assert_allclose(np.ptp(historical,axis=0).ravel(),prev.range_dB,atol=1.e-10,rtol=0)
    return ref,bare,fields,tab_bare,pd.DataFrame(cost)

def base():
    a,e,p=np.meshgrid(AZ,EL,POL,indexing='ij')
    return pd.DataFrame(dict(GHz=10,az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel(),
                             region=np.where(e.ravel()==0,'broadside','oblique')))

def control_data(ref):
    s=base()
    r=db(np.stack([ref[k] for k in GRIDS]))
    allr=db(np.stack(list(ref.values())))
    nominal=r[-1]
    for name,v in ref.items():s[name+'_dBsm']=db(v).ravel()
    s['ref_dBsm']=nominal.ravel()
    s['depth_dB']=(nominal.max(axis=0)-nominal).ravel()
    s['depth_bin']=10*(s.depth_dB//10)
    s['low_dBsm']=r.min(0).ravel()
    s['high_dBsm']=r.max(0).ravel()
    s['range_dB']=np.ptp(r,0).ravel()
    s['four_dB']=np.ptp(np.concatenate([r,db(ref['Dense'])[None]]),0).ravel()
    s['four']=s.four_dB<=.5
    s['expanded_dB']=np.ptp(allr,0).ravel()
    s['screened']=s.range_dB<=.5
    s['expanded']=s.expanded_dB<=.5
    # Phase can change appreciably even when the level range is small.
    s['max_pair_phase_deg']=np.max([abs(np.angle(ref[k]/ref[j],deg=True))
        for k in GRIDS for j in GRIDS if j!=k],axis=0).ravel()
    assert (s.range_dB<=s.four_dB).all() and (s.four_dB<=s.expanded_dB).all()
    assert (s.screened|~s.expanded).all()
    return s

def states(candidate_dB,controls_dB):
    delta=candidate_dB-controls_dB
    best=abs(delta).min(0)
    worst=abs(delta).max(0)
    # Distinguish sampled passes and opposite-sided misses. A continuous
    # interval can include a plausible pass even if every sampled grid fails.
    high=delta.min(0)>3
    low=delta.max(0)<-3
    status=np.select([worst<=3,high,low,best>3],['inside','high','low','straddle'],default='switch')
    return {'best_dB':best,'worst_dB':worst,'status':status}

def compare(ref,fields,s):
    fixed=db(np.stack([ref[k] for k in GRIDS]))
    every=db(np.stack(list(ref.values())))
    nominal=ref[next(reversed(GRIDS))]
    rows=[]
    for k,x in fields.items():
        u=s[['GHz','az_deg','el_deg','pol','region','ref_dBsm','depth_dB','depth_bin','range_dB','four_dB','expanded_dB','screened','four','expanded']].copy()
        level=db(x)
        u['method']=k
        u['level_dBsm']=level.ravel()
        u['delta_dB']=u.level_dBsm-u.ref_dBsm
        u['phase_deg']=np.angle(x/nominal,deg=True).ravel()
        u['difference_mm']=1000*abs(x-nominal).ravel()
        u['miss']=abs(u.delta_dB)>3
        for name,v in ref.items():u[name+'_delta_dB']=(level-db(v)).ravel()
        for prefix,r in [('',fixed),('expanded_',every)]:
            for field,q in states(level,r).items():u[prefix+field]=q.ravel()
        passes=abs(u[[name+'_delta_dB' for name in GRIDS]])<=3
        np.testing.assert_array_equal(u.status=='switch',passes.any(axis=1)&~passes.all(axis=1))
        np.testing.assert_array_equal(u.status=='inside',passes.all(axis=1))
        np.testing.assert_array_equal(u.miss,abs(u[next(reversed(GRIDS))+'_delta_dB'])>3)
        rows.append(u)
    return pd.concat(rows,ignore_index=True)

def groups(d):
    return pd.concat([d.assign(scope='all'),d[d.screened].assign(scope='screened'),
                      d[~d.screened].assign(scope='excluded'),d[d.four].assign(scope='four'),
                      d[d.expanded].assign(scope='expanded')],ignore_index=True)

def scores(d,by):
    z=groups(d)
    keys=['scope','method']+by
    z['abs_dB']=abs(z.delta_dB)
    measure=dict(n=('delta_dB','size'),over3=('miss','sum'),median_dB=('abs_dB','median'),
                 max_dB=('abs_dB','max'),over_half=('abs_dB',lambda u:(u>.5).sum()))
    for prefix in ('','expanded_'):
        for label in ('inside','high','low','straddle','switch'):
            z[prefix+label]=z[prefix+'status']==label
            measure[prefix+label]=(prefix+label,'sum')
    z['older_miss']=abs(z.D_delta_dB)>3
    z['D_to_latest_gain']=z.older_miss&~z.miss
    z['D_to_latest_lost']=~z.older_miss&z.miss
    measure.update({k:(k,'sum') for k in ['older_miss','D_to_latest_gain','D_to_latest_lost']})
    t=z.groupby(keys).agg(**measure).reset_index()
    assert (t.older_miss-t.over3==t.D_to_latest_gain-t.D_to_latest_lost).all()
    assert ((t.inside+t.high+t.low+t.straddle+t['switch'])==t.n).all()
    assert ((t.high+t.low+t.straddle<=t.over3)&(t.over3<=t.n-t.inside)).all()
    return t

def pairs(d,by):
    out=[]
    pairs=[('po',k) for k in d.method.unique() if k!='po']
    pairs.extend([('T9','T18'),('F9','F18'),('T9','F9'),('T18','F18')])
    for old,new in pairs:
        a,b=[d[d.method==k].reset_index(drop=True) for k in [old,new]]
        x=a[['depth_bin','region','el_deg','pol','screened','four','expanded']].copy()
        x['first']=old;x['second']=new
        x['gain']=a.miss&~b.miss
        x['lost']=~a.miss&b.miss
        x['worse']=abs(b.delta_dB)>abs(a.delta_dB)+1.e-6
        m=np.stack([abs(a[k+'_delta_dB'])>3 for k in GRIDS])
        n=np.stack([abs(b[k+'_delta_dB'])>3 for k in GRIDS])
        x['gain_each']=(m&~n).all(0)
        x['lost_each']=(~m&n).all(0)
        x['more_accurate_each']=np.stack([abs(a[k+'_delta_dB'])>abs(b[k+'_delta_dB'])+1.e-6 for k in GRIDS]).all(0)
        x['less_accurate_each']=np.stack([abs(b[k+'_delta_dB'])>abs(a[k+'_delta_dB'])+1.e-6 for k in GRIDS]).all(0)
        x['first_miss']=a.miss
        x['second_miss']=b.miss
        out.append(groups(x))
    raw=pd.concat(out,ignore_index=True)
    keys=['scope','first','second']+by
    t=raw.groupby(keys).agg(n=('gain','size'),**{k:(k,'sum') for k in
       ['first_miss','second_miss','gain','lost','worse','gain_each','lost_each','more_accurate_each','less_accurate_each']}).reset_index()
    assert ((t.first_miss-t.second_miss)==(t.gain-t.lost)).all()
    assert (t.gain_each<=t.gain).all() and (t.lost_each<=t.lost).all()
    return t

def increments(ref,bare,fields,tab):
    names=list(GRIDS)
    x=base()
    I={k:ref[k]-bare[k] for k in names}
    it=fields['po']-tab['po']
    r=names[-1]
    for k in names:
        x[k+'_inc_dBsm']=db(I[k]).ravel()
        x[k+'_inc_error_dB']=(db(it)-db(I[k])).ravel()
    for key,data in [('whole',ref),('bare',bare),('inc',I)]:
        z=db(np.stack([data[k] for k in names]))
        x[key+'_range_dB']=np.ptp(z,0).ravel()
        x[key+'_screened']=x[key+'_range_dB']<=.5
        x[key+'_ref_dBsm']=z[-1].ravel()
    x['joint']=x.whole_screened&x.bare_screened&x.inc_screened
    x['depth_dB']=(db(I[r]).max(0)-db(I[r])).ravel()
    x['depth_bin']=10*(x.depth_dB//10)
    x['tab_inc_dBsm']=db(it).ravel()
    x['inc_error_dB']=x.tab_inc_dBsm-x.inc_ref_dBsm
    x['inc_phase_deg']=np.angle(it/I[r],deg=True).ravel()
    x['inc_diff_mm']=1000*abs(it-I[r]).ravel()
    x['inc_miss']=abs(x.inc_error_dB)>3
    x['inc_status']=states(db(it),db(np.stack(list(I.values()))))['status'].ravel()
    for label,b in tab.items():
        x[label+'_bare_dBsm']=db(b).ravel()
        x[label+'_bare_error_dB']=(db(b)-db(bare[r])).ravel()
        x[label+'_bare_phase_deg']=np.angle(b/bare[r],deg=True).ravel()
        x[label+'_bare_diff_mm']=1000*abs(b-bare[r]).ravel()
        x[label+'_whole_diff_mm']=1000*abs(fields[label]-ref[r]).ravel()
        x[label+'_whole_error_dB']=(db(fields[label])-db(ref[r])).ravel()
        x[label+'_whole_miss']=abs(x[label+'_whole_error_dB'])>3
        # Test both bare choices on every reference. The same increment
        # is carried over by construction in both tab settings.
        for k in names:
            np.testing.assert_allclose((it-I[k])+(b-bare[k]),fields[label]-ref[k],atol=2.e-12,rtol=0)
        large=np.stack([abs(it-I[k])>abs(b-bare[k]) for k in names])
        x[label+'_inc_larger_each']=large.all(0).ravel()
    return x

def inc_groups(d,by):
    x=pd.concat([d.assign(scope='all')]+[d[d[k]].assign(scope=k)
        for k in ['whole_screened','inc_screened','joint']],ignore_index=True)
    x['inc_gain']=x.po_whole_miss&~x.option_whole_miss
    x['inc_lost']=~x.po_whole_miss&x.option_whole_miss
    x['inc_switch']=x.inc_status=='switch'
    x['option_worse_mm']=x.option_whole_diff_mm>x.po_whole_diff_mm
    rms=lambda v:np.sqrt(np.mean(v**2))
    return x.groupby(['scope']+by).agg(n=('pol','size'),
        **{k:(k,'sum') for k in ['inc_miss','inc_switch','po_whole_miss','option_whole_miss','inc_gain','inc_lost',
          'po_inc_larger_each','option_inc_larger_each','option_worse_mm']},
        **{k+'_rms':(k,rms) for k in ['inc_diff_mm','po_bare_diff_mm','option_bare_diff_mm',
            'po_whole_diff_mm','option_whole_diff_mm']}).reset_index()

def write(path,t,make):
    if make:
        t.to_csv(path,index=False,compression={'method':'gzip','mtime':0} if path.suffix=='.gz' else None)
    pd.testing.assert_frame_equal(pd.read_csv(path),t,check_dtype=False,rtol=1.e-9,atol=1.e-9)

def main(make):
    ref,bare,fields,tab_bare,cost=load()
    s=control_data(ref)
    d=compare(ref,fields,s)
    x=increments(ref,bare,fields,tab_bare)
    np.testing.assert_array_equal(s.screened,x.whole_screened)
    assert len(d)==6*432 and not d.duplicated(['method','az_deg','el_deg','pol']).any()
    switch=d[d.screened&(d.status=='switch')].reset_index(drop=True)
    for name,t in [('controls.csv',s),('levels.csv.gz',d),('sensitive.csv',switch),
             ('counts.csv',scores(d,[])),('regions.csv',scores(d,['region'])),
             ('cuts.csv',scores(d,['el_deg','pol'])),('depth.csv',scores(d,['depth_bin'])),
             ('paired.csv',pairs(d,[])),('paired_cuts.csv',pairs(d,['el_deg','pol'])),
             ('timing.csv',cost),('increment.csv',x),('inc_regions.csv',inc_groups(x,['region'])),
             ('inc_depth.csv',inc_groups(x,['depth_bin'])),('inc_cuts.csv',inc_groups(x,['el_deg','pol']))]:
        write(HERE/name,t,make)
    if make:
        from figures import plot_all
        plot_all(s,d,x,list(GRIDS))
    for fig in ['tab','span9','span18','controls','increment','sensitivity']:
        assert (HERE/(fig+'.png')).is_file()
    print('Verified 2,592 candidate comparisons to ten quadrilateral controls and 432 tab field decompositions.')
if __name__=='__main__':main('generate' in sys.argv[1:])
