"""Combine the controls before looking at the candidate differences."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
P=HERE.parent
sys.path.insert(0,str(P/'R2'))
import analyze as a
ID=['GHz','az_deg','el_deg','pol']
TAG=['F641','F756','F871','A905','H871','S24']
OLD=['C','D','Order','Angle','Dense','Q15','Q20']
METHOD=['po','option','T9','F9','T18','F18']
GATES=['all','forward','six','excluded','joint','amplitude','both','historical']
LIMIT=1-10**(-.5/20)

def controls():
    data=[a.load(n,False) for n in (40,48,56)]
    data.extend(a.field(P/f'R{i}/{f}.npz',False) for i,f in [(5,'aft'),(6,'order'),(7,'span24')])
    c=pd.read_csv(P/'R4/controls.csv').sort_values(ID[:3]+['pol'],ascending=[True,True,True,False]).reset_index(drop=True)
    for v,k in zip(a.CUT,ID[1:]):np.testing.assert_array_equal(v.ravel(),c[k].to_numpy())
    assert len(c)==432 and c.GHz.eq(10).all() and not c.duplicated(ID).any()
    d=c[ID+['region','depth_dB','depth_bin','ref_dBsm']].copy()
    fields=['amp','bare','increment']
    for k in fields:
        z=np.stack([x[k].ravel() for x in data])
        v=a.db(z)
        for t,h in zip(TAG,v):
            d[t+'_'+k+'_dBsm']=h
            if k=='amp' and t in TAG[:3]:np.testing.assert_allclose(h,c[t+'_dBsm'],atol=1.e-9)
        d[k+'_range_dB']=np.ptp(v,axis=0)
        d[k+'_phase_deg']=np.max(abs(a.phase(z,z[2])),axis=0)
        d[k+'_relative']=np.max(abs(z/z[2]-1),axis=0)
        if k=='amp':
            for i,s in enumerate(['forward','aft','order','six'],3):
                d[s+'_range_dB']=np.ptp(v[:i],axis=0)
                d[s]=d[s+'_range_dB']<=.5
            d['low_dBsm']=v.min(0)
            d['high_dBsm']=v.max(0)
            np.testing.assert_allclose(v[2],d.ref_dBsm,atol=1.e-9)
            prior=c[[t+'_dBsm' for t in OLD]].to_numpy().T
            d['historical_range_dB']=np.ptp(np.vstack([v,prior]),axis=0)
    d['all']=True
    d['excluded']=~d.six
    d['joint']=d[[k+'_range_dB' for k in fields]].max(axis=1)<=.5
    d['amplitude']=d[[k+'_relative' for k in fields]].max(axis=1)<=LIMIT
    d['both']=d.joint & d.amplitude
    d['historical']=d.historical_range_dB<=.5
    np.testing.assert_array_equal(d.forward,c.screened)
    assert d.forward.sum()==404 and d.aft.sum()==384
    return d

def classify(d):
    raw=pd.read_csv(P/'R4/levels.csv.gz')
    assert len(raw)==2592 and set(raw.method)==set(METHOD)
    col=ID+['method','level_dBsm','phase_deg','difference_mm','delta_dB','miss']
    v=raw[col].merge(d,on=ID,validate='many_to_one')
    assert len(v)==2592 and not v.duplicated(ID+['method']).any()
    np.testing.assert_allclose(v.level_dBsm-v.ref_dBsm,v.delta_dB,atol=1.e-9)
    np.testing.assert_array_equal(v.miss,v.delta_dB.abs()>3)
    base=v.loc[v.method=='po',ID+['level_dBsm']].rename(columns={'level_dBsm':'PO_dBsm'})
    v=v.merge(base,on=ID,validate='many_to_one')
    for t in TAG:v[t+'_delta_dB']=v.level_dBsm-v[t+'_amp_dBsm']
    e=v[[t+'_delta_dB' for t in TAG]].to_numpy()
    ep=v.PO_dBsm.to_numpy()[:,None]-v[[t+'_amp_dBsm' for t in TAG]].to_numpy()
    m,p=abs(e)>3,abs(ep)>3
    v['miss_all']=m.all(1)
    v['pass_all']=~m.any(1)
    v['switch']=~(v.miss_all|v.pass_all)
    v['gained']=p[:,2]&~m[:,2]
    v['lost']=~p[:,2]&m[:,2]
    v['gained_all']=(p&~m).all(1)
    v['lost_all']=(~p&m).all(1)
    v['po_miss']=p[:,2]
    assert (v.gained.astype(int)-v.lost.astype(int)==v.po_miss.astype(int)-v.miss.astype(int)).all()
    return v

def score(v,by):
    rows=[]
    for gate in GATES:
        for i,x in v[v[gate]].groupby(by,sort=False):
            row=dict(selection=gate,**dict(zip(by,i if isinstance(i,tuple) else (i,))),n=len(x))
            for k in ['miss','po_miss','gained','lost','pass_all','miss_all','switch','gained_all','lost_all']:
                row[k]=x[k].sum()
            assert row['pass_all']+row['miss_all']+row['switch']==len(x)
            for t in TAG:row[t+'_miss']=(abs(x[t+'_delta_dB'])>3).sum()
            row.update(max_dB=x.delta_dB.abs().max(),median_dB=x.delta_dB.abs().median())
            rows.append(row)
    return pd.DataFrame(rows)

def increment(c):
    x=pd.read_csv(P/'R4/increment.csv')
    y=x[ID+['depth_dB','depth_bin','tab_inc_dBsm','inc_error_dB','inc_phase_deg','inc_miss']].merge(
        c[ID+['region','increment_range_dB','increment_phase_deg']+GATES+[t+'_increment_dBsm' for t in TAG]],
        on=ID,validate='one_to_one')
    assert len(y)==432
    for t in TAG:y[t+'_error_dB']=y.tab_inc_dBsm-y[t+'_increment_dBsm']
    np.testing.assert_allclose(y.inc_error_dB,y.F871_error_dB,atol=1.e-9)
    e=abs(y[[t+'_error_dB' for t in TAG]].to_numpy())>3
    y['miss_all']=e.all(1)
    y['switch']=e.any(1)&~e.all(1)
    np.testing.assert_array_equal(y.inc_miss,e[:,2])
    return y

def run(draw):
    c=controls()
    v=classify(c)
    inc=increment(c)
    groups=['forward','aft','order','six','joint','amplitude','both','historical']
    coverage=c.groupby(['region','el_deg','pol'])[groups].sum().reset_index()
    out=score(v,['method'])
    assert out.query("selection=='forward' and method=='po'").miss.item()==124
    assert out.query("selection=='forward' and method=='option'").miss.item()==100
    assert out.query("selection=='forward' and method=='option'").gained.item()==52
    rows=[]
    for s in GATES:
        for i,g in inc[inc[s]].groupby(['region','depth_bin']):
            rows.append(dict(selection=s,region=i[0],depth_bin=i[1],n=len(g),miss=g.inc_miss.sum(),
                miss_all=g.miss_all.sum(),switch=g.switch.sum()))
    for fn,d in [('controls.csv',c),('coverage.csv',coverage),('levels.csv.gz',v),('counts.csv',out),
            ('cuts.csv',score(v,['method','el_deg','pol'])),('depth.csv',score(v,['method','depth_bin'])),
            ('regions.csv',score(v,['method','region'])),('increment.csv',inc),('inc_depth.csv',pd.DataFrame(rows))]:
        a.saved(HERE,fn,d,draw)
    if draw:
        from charts import plot
        plot(v,inc)
        print(coverage.to_string(index=False))
    print('Verified six controls, 2,592 candidate levels and 432 complex increments.')
if __name__=='__main__':run('generate' in sys.argv[1:])
