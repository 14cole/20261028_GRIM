"""Audit all three geometric interventions and the corresponding changes in complex fields."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from records import PREV,load,db
def eq(x,y):np.testing.assert_allclose(x,y,rtol=1e-9,atol=1e-9)
def csv(k):return pd.read_csv(HERE/(k+'.csv'),float_precision='round_trip')

def geometry():
    with np.load(HERE.parent/'surfaces.npz') as baseline, np.load(HERE.parent/'strips/mesh.npz') as outer, np.load(HERE/'mesh.npz') as g:
        a,b,c,d=baseline['s3_std'],outer['triangles'],g['triangles'],baseline['s3_reverse']
        z=a[:,:,2]
        fin=g['fin']
        strips=~fin&((z.max(1)<.05080001)|(z.min(1)>.20319999))
        inner=~fin&~strips
        assert (strips.sum(),inner.sum(),fin.sum())==(1152,3024,3456)
        for first,second,region in [(a,b,strips),(b,c,inner),(c,d,fin)]:
            assert np.array_equal(np.any(first!=second,axis=(1,2)),region)
            assert np.array_equal(second[region],d[region])
            def vertices(t):return np.unique(t[region].reshape(-1,3),axis=0)
            assert np.array_equal(vertices(first),vertices(second))
        p=a[~fin].reshape(-1,6,3)
        assert np.linalg.svd(p-p.mean(1,keepdims=True),compute_uv=False)[:,-1].max()<1e-12
        def area(x):return np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1).sum()/2
        assert max(abs(area(a)-area(b)),abs(area(a)-area(c)))<1e-12
        panels=csv('panels')
        assert len(panels)==3816
        for name,mask in [('strip',strips),('inner',inner),('fins',fin)]:
            rows=panels[panels.surface==name]
            assert 2*len(rows)==mask.sum()
            def diagonals(t):
                pairs=t[mask].reshape(-1,6,3)
                return [np.linalg.norm(x[0]-x[1])*1000 for x in
                        (vert[count==2] for vert,count in (np.unique(q,axis=0,return_counts=True) for q in pairs))]
            eq(rows.original_mm,diagonals(a))
            eq(rows.reversed_mm,diagonals(d))
            assert rows.gap_mm.max() < (.00241 if name=='fins' else 1e-8)
            assert (rows.original_mm>14.9896229).sum()==0
            assert (rows.reversed_mm>14.9896229).sum()==(936 if name=='fins' else 0)
        with np.load(HERE/'fields_6_10_16_s3_wall.npz') as out:
            assert out['mode'].tolist()==[32,40]
            assert out['triangles']==7632 and out['rows']==11544 and out['meridian']==733
            assert out['residual'].max()<1e-9 and out['audit'][:,-1].max()<1e-9
            assert out['sym'].max()<1e-9 and np.isfinite(out['root']).all()
            eq(out['root_xyz'],g['xyz'])
            eq(g['xyz'],outer['xyz'])
            eq(out['seams'],[.2159,.0381])
            eq(out['band_mm'],1000*np.linalg.norm(c-np.roll(c,1,axis=1),axis=2).max())

def scores():
    d=csv('levels')
    prior=pd.read_csv(HERE.parent/'strips/levels.csv')
    assert len(d)==432
    eq(d.ref_dBsm,prior.ref_dBsm)
    eq(d.depth_dB,prior.depth_dB)
    for k in ['po','option']:eq(d[k+'_dB'],prior[k+'_dB'])
    with np.load(HERE.parent/'strips/fields_6_10_16_s3_strip.npz') as a, np.load(HERE/'fields_6_10_16_s3_wall.npz') as b:
        z={'strips':a['amp'][-1],'wall':b['amp'][-1],'lower':b['amp'][0]}
        refined=[*a['amp'],*b['amp']]
    for k,v in [('original','s3_std'),('all','s3_reverse'),('old_A','s1_std'),('old_W','s1_wall'),
                ('old_F','s1_fins'),('old_D','s1_reverse')]:
        z[k]=load(v)['amp'][-1]
    refined.extend([f for k in ['s3_std','s3_reverse','s2_std','s2_reverse'] for f in load(k)['amp']])
    earlier=[z[k] for k in ('old_A','old_W','old_F','old_D')]+[load('s1_std')['amp'][0]]
    earlier.extend([load(k)['amp'][-1] for k in ('band5','band7','finer_rule','old_shell')])
    assert len(refined+earlier)==21
    for x,values in [(d.three_row_range_dB,refined[:8]),(d.refined_range_dB,refined),(d.range_dB,refined+earlier)]:
        eq(x,np.ptp(db(np.stack(values)),axis=0).ravel())
    for k,x in z.items():
        eq(d[k+'_dBsm'],db(x).ravel())
        eq(d[k+'_dB'],db(x).ravel()-d.ref_dBsm)
    for k in ('po','option'):
        with np.load(PREV/(k+'_3.npz')) as f:eq(db(f['amp'][:,:,2]).ravel(),d[k+'_dBsm'])
    changes=csv('stages')
    assert len(changes)==432*12
    for (i,j),x in changes.groupby(['first','second']):
        eq(x.first_dBsm,db(z[i]).ravel())
        eq(x.second_dBsm,db(z[j]).ravel())
        eq(x.signed_dB,(db(z[j])-db(z[i])).ravel())
        eq(x.depth_dB,(db(z[i]).max(axis=0)-db(z[i])).ravel())
        eq(x.field_change_m,abs(z[j]-z[i]).ravel())
        assert ((abs(x.signed_dB)>3)==x.over3).all()
    for row in csv('stage_depth').itertuples():
        sub=changes[(changes.change==row.change)&(changes.depth_from_dB==row.depth_from_dB)]
        assert (row.n,row.over3,row.within_half)==(len(sub),sub.over3.sum(),sub.within_half.sum())
    for row in csv('stage_polar').itertuples():
        sub=changes[(changes.change==row.change)&(changes.region==row.region)&(changes.pol==row.pol)]
        assert (row.n,row.over3)==(len(sub),sub.over3.sum())
    for (region,pol),t in csv('field').groupby(['region','pol']):
        eq(t.projection.sum(),1.)
        assert len(t)==3
        mask=(d.el_deg!=0)==(region=='oblique')
        if pol!='both':mask=mask&(d.pol==pol)
        delta=(z['all']-z['original']).ravel()[mask]
        for i,j,tag in [('original','strips','strips_only'),('strips','wall','inner_only'),('wall','all','fins_only')]:
            f=t[t.change==tag].iloc[0]
            assert f.n==len(delta)
            diff=(z[j]-z[i]).ravel()[mask]
            eq(f.rms_m,np.sqrt(np.mean(abs(diff)**2)))
            eq(f.total_rms_m,np.sqrt(np.mean(abs(delta)**2)))
            eq(f.projection,(diff*delta.conj()).real.sum()/(abs(delta)**2).sum())
    timings=csv('cost')
    assert set(timings.group)=={'original','strips','wall','all'}
    assert (timings.rows==11544).all() and (timings.triangles==7632).all()
    assert (timings[['cpu_s','wall_s','peak_MiB']]>0).all().all()
    for k in ['face','overview_full_10','tab_full_10','inner_full_10','fins_full_10']:
        assert (HERE/(k+'.png')).stat().st_size>10000
if __name__=='__main__':
    geometry()
    scores()
    print('R2 wall follow-up verified 1,152 strip, 3,024 inner wall and 3,456 fin triangles, 21 controls and 5,184 signed changes.')
