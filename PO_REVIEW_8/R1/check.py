"""Verify the recorded geometry, complex arrays and tables without loading GRIM."""
from evidence import *
from models import outlines,mesh

def eq(a,b):
    np.testing.assert_allclose(np.asarray(a).ravel(),np.asarray(b).ravel(),atol=1e-8,rtol=0)

def radius_at(line,z):
    r,h=line.T
    hit=np.flatnonzero((h[:-1]>z)&(h[1:]<z))
    assert len(hit)<=1
    if len(hit)==0:return 0.
    j=hit[0]
    return r[j]+(r[j+1]-r[j])*(z-h[j])/(h[j+1]-h[j])

def check_envelope():
    for key,case in CASES.items():
        A,B,U=outlines(*case)
        z=np.unique(np.concatenate([a[:,1] for a in (A,B,U)]))
        for w in [.13,.5,.81]:
            for point in z[:-1]+w*np.diff(z):
                eq(radius_at(U,point),max(radius_at(A,point),radius_at(B,point)))
        for flip in [False,True]:
            for line in (A,B,U):
                t=mesh(line,40,flip)
                lookup=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])
                edges=set(map(tuple,lookup.reshape(-1,6)))
                assert len(edges)==len(lookup)
                assert set(map(tuple,lookup[:,::-1].reshape(-1,6)))==edges
    print('R1 verified axial envelopes, closed meshes, winding and volumes.')

def controls():
    for revision in ['mid','new']:
        contacts=read(revision+'_contacts')
        assert len(contacts)==401 and contacts.expected.sum()==222
        eq(contacts.expected,contacts.actual)
        eq(contacts.actual,contacts.grouped_hit)
        eq(contacts.loc[contacts.expected,'nearest_mm'],contacts.loc[contacts.expected,'found_mm'])
        p=read(revision+'_pressure')
        assert len(p)==288 and p.expected.sum()==198
        assert not p[['false_hit','miss','wrong_place','list_change']].any().any()
        eq(p.target_mm,p.found_mm)
        eq(p.expected,p.target_mm<=p.cut_mm)
        s=read(revision+'_short')
        assert len(s)==11 and (s.warning_count==0).all()
        eq(s.rim_mm,np.zeros(11))
        assert read(revision+'_guard').error.isna().all()
    for rev in METHODS:
        s=read(rev+'_slants')
        assert len(s)==(144 if rev=='union' else 72)
        eq(s.joint_mm/s.width_mm,s.ratio)
        if rev=='new':eq(s.ratio,np.ones(72))
        g=s.dropna(subset=['solo_mm'])
        eq(g.solo_mm,g.joint_mm)
        t=read(rev+'_rim')
        assert len(t)==64
        eq(t.ratio,t.alone_mm/t.full_mm)
        eq(t.alone_mm,t.group_mm)
    cost=read('ghost_body')
    assert len(cost)==24 and cost.residual.max()<1e-9
    assert (cost.warnings=='[]').all()
    print('R1 verified prior contacts, slanted cuts, radius sweeps and GHOST checks.')

def fields():
    d=read('levels')
    assert d.groupby('group').size().to_dict()==dict(original=3168,thin=1728,round=2304,modal=2304,
                                                     slant=1152,whole=576)
    assert not d.duplicated(['group','case','bounce','el_deg','az_deg','pol']).any()
    q=complete()
    assert list(d)==list(q)
    for name in d:
        if q[name].dtype=='object':
            assert (d[name]==q[name]).all()
        else:eq(d[name],q[name])
    eq(d.screened,d.range_dB<=.5)
    peaks=d.groupby(['group','case','bounce','el_deg','pol']).ref_dBsm.transform('max')
    eq(peaks-d.ref_dBsm,d.depth_dB)
    for mode in METHODS:
        eq(d[mode+'_dB'],d[mode+'_dBsm']-d.ref_dBsm)
        prior=d[d.group.isin(['original','thin'])]
        eq(prior[mode+'_dBsm'],prior[mode+'_list_dBsm'])
    for tab in ['totals','depth','summary','hold','cuts']:
        totals=read(tab)
        keys=['group']+[c for c in ['case','GHz','el_deg','bounce','pol','held','depth_from_dB'] if c in totals]
        for (scope,mode),b in totals.groupby(['scope','method']):
            v=d[d.screened] if scope=='screened' else d
            err=v[mode+'_dB'].abs()
            expected=v[keys].assign(err=err,over3=err>3,gain=(v.base_dB.abs()>3)&(err<=3),
                                 loss=(v.base_dB.abs()<=3)&(err>3))
            agg=expected.groupby(keys).agg(n=('err','size'),over3=('over3','sum'),gain=('gain','sum'),
                             loss=('loss','sum'),max_dB=('err','max'),median_dB=('err','median'))
            supplied=b.set_index(keys).sort_index()
            assert agg.index.equals(supplied.index)
            eq(agg.values,supplied[agg.columns].values)
    for group,key in d[['group','case']].drop_duplicates().itertuples(index=False):
        assert (HERE/'plots'/f'{group}_{key}.png').stat().st_size>10000
    from density import samples
    fresh=samples()
    old=read('density')
    assert len(old)==1728
    for k in old:
        if fresh[k].dtype=='object':assert (old[k]==fresh[k]).all()
        else:eq(old[k],fresh[k])
    before=fresh.mid_dB.abs()>3
    after=fresh.new_dB.abs()>3
    for suffix,extra in [('summary',[]),('depth',['pol','depth_from_dB'])]:
        keys=['case','sides']+extra
        recomputed=fresh[keys].assign(n=1,mid=before,new=after,gain=before&~after,loss=after&~before).groupby(keys).sum()
        stored=read('density_'+suffix).set_index(keys)
        assert recomputed.index.equals(stored.index)
        eq(recomputed.values,stored.values)
    assert (HERE/'rims.png').stat().st_size>10000
    print(f'R1 verified {len(d):,} signed rows and all depth, angle, frequency and held-back counts.')

if __name__=='__main__':
    check_envelope()
    controls()
    fields()
