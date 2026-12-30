"""Recompute signed scores, screens and counts from the saved amplitudes offline."""
from geometry import *
from axes import *
import pandas as pd
if not __debug__:
    raise ValueError('Run with assertions enabled.')
def read(k):
    return pd.read_csv(HERE/(k+'.csv'),float_precision='round_trip')
def eq(x,y):
    np.testing.assert_allclose(np.ravel(x),np.ravel(y),rtol=0.,atol=2e-9)
def load(k):
    with np.load(HERE/(k+'.npz')) as d:return {s:d[s] for s in d}
series=read('series')
assert len(series)==12
assert series.series_check_dB.max()<1e-6 and series.air_check_dB.max()<1e-6
eq(series.series_dBsm,db(series.real+1j*series.imag))
styles=['whole','matched','split','shift','mixed','fine','remove','pairs','rings','union','flip']
levels={k:load('po_'+k) for k in styles}
lengths=read('lengths')
for a in lengths.itertuples():
    d=levels[a.style]
    eq(d[a.case+'_length'][:,FS.index(a.GHz)],
       [a.front,a.front_expected_pair,a.rear,a.rear_expected_pair])
    eq(d[a.case+'_triangles'],a.triangles)
pieces=read('pieces')
for (name,style,f,station),q in pieces.groupby(['case','style','GHz','station']):
    r,w,n,skins=CASES[name]
    adj=skins[:2] if station=='front' else skins[1:]
    assert all(bool(t.nominal_pair)==(set([t.first,t.second])==set(adj)) for t in q.itertuples())
    eq(q.weighted_mm,q.fraction*(2000*n*r*np.sin(np.pi/n)))
    a=lengths[(lengths.case==name)&(lengths['style']==style)&(lengths.GHz==f)].iloc[0]
    eq(a[station],q.fraction.sum())
    eq(a[station+'_expected_pair'],q[q.nominal_pair].fraction.sum())
expected={'sphere':12,'ibc':6,'polygon':9,'union':9,'cylinder':len(WALL_FS)*3}
baseline={'sphere':'scalar','ibc':'ghost','polygon':'mixed','union':'mixed','cylinder':'mixed'}
for title,total in expected.items():
    rows=read(title+'_levels')
    assert len(rows)==144*total and rows.el_deg.eq(0).all()
    assert not rows.duplicated(['case','GHz','az_deg','pol']).any()
    for (name,f),q in rows.groupby(['case','GHz']):
        eq(np.repeat(AZ,2),q.az_deg)
        assert list(q.pol)==['VV','HH']*len(AZ)
        fill=lambda b:np.full((len(AZ),2),b)
        if title=='sphere':
            rec=series[(series.name==name)&(series.GHz==f)].iloc[0]
            ref=fill(rec.series_dBsm)
            spread=fill(rec.series_check_dB)
            fields={'scalar':fill(rec.scalar_dBsm)}
            for n in [16,32]:
                d=load(f'sphere_{name}_{n}_{f}')
                assert d['panels']==(len(STACKS[name])+1)*n
                fields['panels'+str(n)]=db(sweep(d['amp']))
        elif title=='ibc':
            d=load(f'ibc_{name[1:]}_{f}')
            assert d['panels']==40 and d['check_dB']<1e-6
            ref=fill(db(d['ref']))
            spread=fill(float(d['check_dB']))
            fields=dict(ghost=db(sweep(d['amp'])))
        else:
            fields={k:db(d[name+'_amp'][:,FS.index(f)]) for k,d in levels.items()}
            if title=='polygon':
                ref=fields['whole']
                spread=abs(fields['split']-ref)
            elif title=='union':
                ref=fields['union']
                spread=abs(fields['flip']-ref)
                fields={k:fields[k] for k in ['mixed','flip','rings','remove','pairs']}
            else:
                ref=db(sweep(load(f'wall_{name}_{f}_16')['amp']))
                fields['coarse']=db(sweep(load(f'wall_{name}_{f}_10')['amp']))
                spread=abs(fields['coarse']-ref)
        eq(ref,q.ref_dBsm)
        eq(ref.max(axis=0)-ref,q.depth_dB)
        eq(spread,q.spread_dB)
        eq(spread<=.5,q.screened)
        for key,x in fields.items():
            eq(x,q[key+'_dBsm'])
            eq(x-ref,q[key+'_dB'])
    for tab in ['totals','depth','cases','cuts']:
        stats=read(tab)
        for t in stats[stats.study==title].itertuples():
            v=rows[rows.screened] if t.scope=='screened' else rows
            for k in ['case','GHz','pol','depth_from_dB']:
                if hasattr(t,k):v=v[v[k]==getattr(t,k)]
            e=v[t.method+'_dB'].abs()
            b=v[baseline[title]+'_dB'].abs()
            eq([t.n,t.over3,t.over_half,t.gain,t.loss,t.worse,t.max_abs_dB,t.median_abs_dB],
               [len(v),(e>3).sum(),(e>.5).sum(),((e<=3)&(b>3)).sum(),((e>3)&(b<=3)).sum(),
                (e>b+1e-6).sum(),e.max(),e.median()])
    print('R5 checked',len(rows),title,'rows including signed errors, screens and count tables.')
