"""Recompute all published levels, phase offsets, mesh ranges and miss counts from complex archives."""
from score import *

def near(a,b):
    np.testing.assert_allclose(a,b,rtol=2e-9,atol=2e-9)

def checkraw():
    with np.load(HERE/'outline.npz') as z:
        near(z['axis'],z['nose'])
        near(z['foot'],np.zeros(3))
        assert z['triangles']==14752 and z['sides']==44 and z['bare_triangles']==3344
        assert len(z['line3'])==24 and len(z['line5'])==40
        for key in ('line3','line5'):
            q=z[key]
            near(q[[0,-1]],[[0,2.4384],[0,0]])
            assert (np.diff(q[:,1])<=0).all()
    for f in (3,5):
        with np.load(HERE/f'ghost_{f}.npz') as z:
            assert np.all(z['converged']) and z['residual'].max()<1e-10
            near(z['az'],c.AZ)
            near(z['el'],c.EL)
            near(z['p'],[8,12,16])
            for j,p in enumerate(z['p']):
                with np.load(HERE/f'smooth_{f}_{p}.npz') as a:
                    for k in ('amp','intervals','residual','cond','cpu_s','wall_s','peak_MiB'):
                        near(z[k][j],a[k])
                    near(a['amp'],np.tile(a['amp'][0],(72,1,1)))
        g,v=bare(f)
        assert np.ptp(db(g),axis=0).max()<=.05
        assert abs(db(v['outline'+str(f)])-db(v['extracted'])).max()<1e-5
        assert abs(np.angle(v['outline'+str(f)]/v['extracted'],deg=True)).max()<1e-4
        for n in (4,5):
            with np.load(HERE/f'ring_{n}_{f}_efie.npz') as e,np.load(HERE/f'ring_{n}_{f}_cfie.npz') as h:
                near(e['line'],h['line'])
                near(e['line'][[0,-1]],[[0.,2.4384],[0.,0.]])
                assert (e['line'][:,0]>=0).all() and (np.diff(e['line'][:,1])<=0).all()
                for z in [.0381,.2159]:
                    assert np.isclose(e['line'][:,1],z).sum()==1
            with np.load(HERE/f"fields_{n}_{f}_{8 if n==4 else 12}_{'trial' if n==4 else 'std'}.npz") as a:
                near(a['seams'],[.2159,.0381])
                assert a['root'].size==0 and a['sym'].max()<1e-9
    saved=pd.read_csv(HERE/'timing.csv')
    t=timings()
    assert saved.source.tolist()==t.source.tolist()
    for k in ('cpu_s','wall_s','peak_MiB','residual','cond'):near(saved[k].to_numpy(),t[k].to_numpy())
    assert (saved.residual<1e-8).all() and (saved.cond>0).all()

def checkframe(label):
    z=pd.read_csv(HERE/(label+'_levels.csv.gz'),dtype={'el_deg':float,'depth_from_dB':float,'all_from_dB':float})
    assert len(z)==(33 if label=='bare' else 5*4)*432
    for (shape,f),x in z.groupby(['shape','GHz']):
        if label=='bare':r,v=bare(f)
        else:r,v,_,_=thesis(shape[:-1],f,int(shape[-1]))
        assert set(x.method)==set(v)
        y=db(r)
        for k,a in v.items():
            d=x[x.method==k]
            assert len(d)==432
            near(d.range_dB,np.ptp(y,axis=0).ravel())
            near(d.ref_dBsm,y[0].ravel())
            near(d.level_dBsm,db(a).ravel())
            near(d.delta_dB,(db(a)-y[0]).ravel())
            near(d.depth_dB,(y[0].max(0)-y[0]).ravel())
            near(d.depth_all_dB,(y[0].max((0,1))-y[0]).ravel())
            near(d.shift_deg,np.angle(a/r[0],deg=True).ravel())
            near(d.delta_m,abs(a-r[0]).ravel())
            near(d.rel_pct,100*abs(a/r[0]-1).ravel())
            near(d.phase_spread_deg,np.ptp(np.angle(r/r[0],deg=True),axis=0).ravel())
            assert (d.over_half==(abs(d.delta_dB)>.5)).all()
            assert (d.all_over3==(abs(db(a)-y).min(0)>3).ravel()).all()
            assert (d.any_over3==(abs(db(a)-y).max(0)>3).ravel()).all()
            assert (d.screened==(d.range_dB<=.5)).all()
            assert (d.over3==(abs(d.delta_dB)>3)).all()
            before=abs(db(v['PO' if label=='bare' else 'base'])-y[0]).ravel()>3
            assert np.all(d.gained==(before&~d.over3)) and np.all(d.lost==(~before&d.over3))
    for report,keys in [('totals',[]),('cuts',['el_deg','pol']),('depth',['pol','depth_from_dB']),('all_depth',['pol','all_from_dB'])]:
        raw=pd.read_csv(HERE/f'{label}_{report}.csv')
        g=['scope','shape','GHz','method']+keys
        grouped=pd.concat([z.assign(scope='all'),z[z.screened].assign(scope='screened')]).groupby(g)
        old=raw.set_index(g).sort_index()
        pd.testing.assert_index_equal(old.index,grouped.size().index,check_names=True)
        near(old.n,grouped.size())
        for k in ('over3','over_half','gained','lost','worse','gained_half','lost_half','all_over3','any_over3'):
            near(old[k],grouped[k].sum())
    print('R3',label,len(z),'signed levels, complex meter and phase offsets verified.')

def checksteps():
    assert 'ModalConvergenceError' in (HERE/'mode_attempt.txt').read_text()
    near(read(HERE/'fields_4_5_8_trial.npz')[-1],read(HERE/'fields_4_5_8_cap.npz')[0])
    x=pd.read_csv(HERE/'decompose.csv.gz')
    for _,s in x.groupby(['GHz','grid']):
        v=s.pivot_table(index=['el_deg','az_deg','pol'],columns='step',values='step_dB')
        near(v.cap+v.triangles+v.equation+v.meridian,v.total)
    assert len(x)==2*2*5*432
    phase=pd.read_csv(HERE/'phase.csv')
    assert len(phase)==72
    q=phase.pivot(index=['GHz','el_deg','pol'],columns='trial',values='delta_dB')
    for k in ['untranslated','conjugate','opposite_phase']:near(q.aligned,q[k])
    assert abs(phase[phase.trial=='aligned'].delta_deg).max()<1.5
    assert phase.groupby('trial').rel_pct.median().idxmin()=='aligned'
    assert len(list(HERE.glob('*.png')))==15
    print('R3 verified all four matched meridian comparisons.')

if __name__=='__main__':
    checkraw()
    checkframe('bare')
    checkframe('trial')
    checksteps()
