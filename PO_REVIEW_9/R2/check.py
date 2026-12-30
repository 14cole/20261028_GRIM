"""Recompute every mesh, angular, current and tab comparison without a field solver."""
from records import *
import mesh
def same(a,b):
    np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-10)

def read(k):return pd.read_csv(HERE/(k+'.csv'),float_precision='round_trip')
def check_mesh(a):
    with np.load(HERE/'surfaces.npz') as z:
        t=dict(z)
    check=mesh.check(t)
    table=read('geometry')
    for k in check.columns:
        if k in ('grid','region'):np.testing.assert_array_equal(check[k],table[k])
        else:same(check[k],table[k])
    for k in t:
        n=int(k[1])
        f=a[k]
        assert f['triangles']==len(t[k])==6864+384*(n-1)
        assert f['rows']==10392+576*(n-1)
        same(f['band_mm'],1000*np.max(np.linalg.norm(t[k]-np.roll(t[k],1,axis=1),axis=2)))
        np.testing.assert_array_equal(a['s1_std']['root_xyz'],f['root_xyz'])
        assert f['meridian']==733 and f['ends']==192
        same(f['seams'],[.2159,.0381])
        assert f['root'].shape==(2,168,18,3,2) and np.isfinite(f['root']).all()
        assert f['mode'].tolist()==[32,40] and f['amp'].shape==(2,72,3,2)
        assert np.maximum(f['residual'],f['sym']).max()<1e-8
        assert f['audit'][:,-1].max()<1e-9
    for i,j,n in [('s1_std','s1_reverse',6864),('s2_std','s2_reverse',7248),('s3_std','s3_reverse',7632)]:
        assert np.any(t[i]!=t[j],axis=(1,2)).sum()==n

def check_fields(a):
    d=read('levels')
    assert len(d)==432
    az,el,pol=np.meshgrid(np.arange(0,360,5),[-60,0,60],['VV','HH'],indexing='ij')
    same(az.ravel(),d.az_deg)
    same(el.ravel(),d.el_deg)
    np.testing.assert_array_equal(pol.ravel(),d.pol)
    z={k:f['amp'][-1] for k,f in a.items()}
    for k in ('po','option'):
        with np.load(PREV/f'{k}_3.npz') as f:z[k]=f['amp'][:,:,2]
    v={k:db(x).ravel() for k,x in z.items()}
    for k in new:v[k+'_cap32']=db(a[k]['amp'][0]).ravel()
    prev=[v[k] for k in old]+[db(a['s1_std']['amp'][0]).ravel()]
    now=[db(a[k]['amp'][m]).ravel() for k in new for m in (0,1)]
    r=np.stack(prev+now)
    assert len(r)==17
    base=v['s3_std']
    same(d.ref_dBsm,base)
    same(d.depth_dB,np.tile(base.reshape(72,6).max(0),72)-base)
    same(d.range_dB,r.max(0)-r.min(0))
    same(d.round8_range_dB,np.ptp(prev,0))
    same(d.refined_range_dB,np.ptp(now,0))
    same(d.local_range_dB,abs(base-v['s2_std']))
    same(d.refined_40_range_dB,np.ptp([v[k] for k in new],0))
    assert np.array_equal(d.screened,d.range_dB<=.5)
    for k in z:
        same(d[k+'_dBsm'],v[k])
        same(d[k+'_dB'],v[k]-base)
        same(d[k+'_best_dB'],abs(r-v[k]).min(0))
        same(d[k+'_worst_dB'],abs(r-v[k]).max(0))
    m=read('movements')
    assert len(m)==432*18
    for (i,j),group in m.groupby(['first','second']):
        same(group.first_dBsm,v[i])
        same(group.second_dBsm,v[j])
        same(group.signed_dB,v[j]-v[i])
        same(group.depth_dB,np.tile(v[i].reshape(72,6).max(0),72)-v[i])
        assert np.array_equal(group.over3,abs(v[j]-v[i])>3)
    for row in read('changes').itertuples():
        select=(d.el_deg==0) if row.region=='broadside' else (d.el_deg!=0)
        diff=abs(v[row.second]-v[row.first])[select]
        assert (row.n,row.within_half,row.over3)==(len(diff),(diff<=.5).sum(),(diff>3).sum())
        same([row.median_dB,row.max_dB],[np.median(diff),max(diff)])
    for row in read('screens').itertuples():
        mask=(d.el_deg==0) if row.region=='broadside' else (d.el_deg!=0)
        take=mask&(d[row.screen]<=.5)
        assert row.at_most_half==take.sum()
        for m in ['po','option']:
            assert getattr(row,m+'_miss')==(abs(v[m]-v[row.nominal])[take]>3).sum()
    for row in read('bands').itertuples():
        take=(d.depth_from_dB==row.depth_from_dB)
        if row.scope=='screened':take&=d.screened
        miss=abs(v[row.method]-base)[take]>3
        prev=abs(v['po']-base)[take]>3
        assert (row.n,row.over3,row.gained,row.lost)==(take.sum(),miss.sum(),(prev&~miss).sum(),(~prev&miss).sum())
    q=read('diagonals')
    for n in (1,2,3):same(q['gap'+str(n)],abs(v[f's{n}_std']-v[f's{n}_reverse']))
    assert (q.gained==((q.gap1>3)&(q.gap3<=3))).all()
    assert (q.lost==((q.gap1<=3)&(q.gap3>3))).all()

def check_pattern(a):
    xyz=a['s1_std']['root_xyz']
    pattern=read('pattern')
    u=pattern.real.to_numpy()+1j*pattern.imag.to_numpy()
    w=weight(xyz)
    same(pattern.share,abs(u)**2)
    same(pattern.share.sum(),1.)
    rot=permutation(xyz)
    same(pattern.alternating_share,abs((u-u[rot]+u[rot[rot]]-u[rot[rot[rot]]])/4)**2)
    train=np.repeat(np.arange(18)%2==0,6)
    get=lambda i:(w[:,None]*a[i]['root'][-1].reshape(168,-1))
    for row in read('currents').itertuples():
        z=get(row.second)
        if row.first!='none':z-=get(row.first)
        norm=np.linalg.norm(z)
        lambdas=np.linalg.eigvalsh(z.conj().T@z)
        same([row.strength,row.top,row.next],[norm,lambdas[-1]/norm**2,lambdas[-2]/norm**2])
    for row in read('transfer').itertuples():
        z=get(row.second)-get(row.first)
        field=(a[row.second]['amp'][-1,:18]-a[row.first]['amp'][-1,:18]).ravel()
        q=u.conj()@z
        gain=np.linalg.lstsq(q[train,None]**2,field[train],rcond=None)[0][0]
        same(gain,row.gain_real+1j*row.gain_imag)
        take=train if row.split=='fit' else ~train
        same(row.current_share,np.linalg.norm(q[take])**2/np.linalg.norm(z[:,take])**2)
        same(row.field_skill,1-np.linalg.norm((field-gain*q**2)[take])**2/np.linalg.norm(field[take])**2)
    assert len(list(HERE.glob('*.png')))==10
if __name__=='__main__':
    a={k:load(k) for k in paths}
    check_mesh(a)
    check_fields(a)
    check_pattern(a)
    print('R2 verified six surface meshes, 17 reference levels per sample, 7,776 signed shifts and the held-angle current check.')
