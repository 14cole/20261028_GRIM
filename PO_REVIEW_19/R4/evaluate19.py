"""Rebuild all levels, root comparisons and checks from saved external solves."""
from drawing19 import *
sys.path.insert(0,str(HERE.parent))
from shared19 import *
import inspect
import sector18
sys.path.insert(0,str(BASE/'R2'))
from reference19 import geometry
from traces import maps

def sites_check(z):
    src=inspect.getsource(sector18.inside)
    src=src[:src.index('    rho=')]+'''    radius=contour(h)
    margin=radius-np.hypot(x,y)
    assert h.min()>0 and h.max()<1.6764 and margin.min()>.005
'''+src[src.index('    # Fin sites'):]
    scope={'contour':radius,'np':np}
    exec(src,scope)
    return scope['inside'](z)

def root_bins(a,z,tag):
    # Match six fixed bins on each side and the two root ends.
    # All groups are integer unions of physical segments on both grids.
    m=geometry(tag+'b')
    q=int(a['root_edges'])//4
    assert q==50
    arm,ix=m[2][-q:],m[3][-q:]
    row,col=np.nonzero(ix)
    order=np.argsort(abs(ix[row,col]))
    assert (ix[row,col]<0).all()
    np.testing.assert_array_equal(abs(ix[row,col])[order]-1,a['root_ids'])
    ends=np.array([[0,3],[1,2],[0,1],[3,2]])[col]
    line=arm[row[:,None],ends][order]
    xyz=np.concatenate([line@u for u in (
        np.eye(3),np.array([[0,1,0],[-1,0,0],[0,0,1]]),
        np.diag([-1,-1,1]),np.array([[0,-1,0],[1,0,0],[0,0,1]]))])
    scope=vars(sys.modules['traces']).copy()
    code=inspect.getsource(maps)
    assert code.count('18 if triangle else 32')==2
    exec(code.replace('18 if triangle else 32','18 if triangle else 24'),scope)
    T=maps(z['root_xyz'],'A',False,6,True)
    W=scope['maps'](xyz,'A',False,6,False)
    for u in [T,W]:
        assert np.abs(u-u.round()).max()<1.e-7
        np.testing.assert_array_equal(u.round().sum(0),1)
    return T.round(),W.round()

def audit(z,tag):
    assert z['tag']==tag and z['case']==tag[0] and z['GHz']==int(tag[1])
    assert list(z['labels'])==FEATURES and list(z['variants'])==FIT
    assert z['N']==19752 and z['ed'].shape==(13104,3)
    check(z,tag[0])
    margins=sites_check(z)
    np.testing.assert_array_equal(np.sort(z['modes']),np.arange(-40,41))
    np.testing.assert_array_equal(z['orders'],[8,26,7,256])
    assert z['window_check']<1.e-12 and z['projected_error']<1.e-9
    assert z['adjoint'].max()<1.e-8 and abs(z['audit'][:,-1]).max()<1.e-9
    inc=z['incident'].reshape(4,85,3,108)
    np.testing.assert_allclose((abs(inc)**2).sum((0,2)),1.,rtol=1.e-12)
    assert 0<z['band_cpu']<z['cpu_s'] and z['sweep'][0]>0
    for k,n in zip(SPACES,[3264,3822]):
        get=lambda key:z[k+'_'+key]
        assert get('amp').shape==(3,108) and get('roots').shape==(3,168,108)
        assert get('energy').shape==(3,4,85,108)
        assert (get('energy')>=0).all() and get('commute')<1.e-9
        assert get('length').shape==(n,) and get('length').min()>0.
        assert get('diag')[:,:,:4].max()<1.e-5
        assert get('condition').shape==(4,) and np.isfinite(get('condition')).all()
        np.testing.assert_allclose(get('fields').sum(1)+np.broadcast_to(z['fixed'],(18,3,2)).reshape(1,108),
            get('amp'),rtol=1.e-12,atol=1.e-12)
        for i,weight in [(1,1),(2,10)]:
            e=get('energy')[i,:,:48].sum(1)
            before=get('energy')[0,:,:48].sum(1)
            obj=get('surface')[i]+12.*weight**2*e
            np.testing.assert_allclose(obj,get('objective')[i],rtol=1.e-8,atol=1.e-10)
            assert np.all(obj<=12.*weight**2*before*(1.+1.e-5)+1.e-12)
        if tag=='D5':
            assert max(get('qr')[:4])<1.e-5 and get('qr')[4]==n
    return margins

def reference(tag,g):
    with np.load(BASE/'R2'/(tag+g+'.npz')) as a:
        assert a['MHz']==int(tag[1])*1000 and a['case']==tag[0] and a['nfit']==48
        assert a['panels']=={'a':30624,'b':44000}[g]
        np.testing.assert_allclose(a['loc'],sites(tag[0]),rtol=0,atol=1.e-13)
        np.testing.assert_array_equal(a['variants'][[0,2,3]],[[0,0],[1,1],[1,10]])
        return {k:a[k] for k in ['amp','held','fin','root_ids','root_edges','roots','bare']}

def norm(x):return np.linalg.norm(x,axis=0)
def angles(z,a,b,tag):
    T,W=root_bins(b,z,tag)
    refs={'ref':b['amp'][0],'fit':b['amp'][2],'coarse':a['amp'][0],'coarse_fit':a['amp'][2]}
    ctrl=W@b['roots'][0].reshape(200,108)
    alt=W@b['roots'][2].reshape(200,108)
    data=[]
    for k in SPACES:
        get=lambda name:z[k+'_'+name]
        plain,w1,strong=get('amp')
        for i,v in enumerate(FIT):
            x=compare(tag,tag[0],int(tag[1]),k,v,get('amp')[i],plain,w1,refs)
            x['ref10_dBsm']=full(level(b['amp'][3]))
            x['ref10_delta_dB']=x.level_dBsm-x.ref10_dBsm
            x['ref10_miss']=abs(x.ref10_delta_dB)>3
            x['ref5_range_dB']=np.ptp(level(b['amp']),axis=0).ravel()
            x['scaled_surface']=full(np.sqrt(get('surface')[i].sum(0)/get('base_surface').sum(0)))
            e=get('energy')[i].sum(0)
            for key,p,q in [('inside',0,48),('body',48,79),('fin',79,85),('tipward',82,85)]:
                x[key]=full(np.sqrt(e[p:q].mean(0)))
            for key in ['held','fin']:
                x['ref_'+key]=full(b[key][0]);x['fit_'+key]=full(b[key][2])
            r=T@get('roots')[i]
            x['root_relative']=full(norm(r-ctrl)/norm(ctrl))
            x['root_fit_relative']=full(norm(r-alt)/norm(alt))
            if i==0:base=x.copy()
            if i==1:base1=x.copy()
            x['both_inside']=(x.body<base.body)&(x.fin<base.fin)
            x['both_gain']=x.gain&x.both_inside
            x['both_loss']=x.loss&x.both_inside
            x['closer_with_interior']=x.both_inside&(x.abs_dB<base.abs_dB)
            x['lower_root']=x.root_relative<base.root_relative
            x['lower_fitted_root']=x.root_fit_relative<base.root_fit_relative
            x['better_both_vs_W1']=(x.body<base1.body)&(x.fin<base1.fin) if i==2 else False
            data.append(x)
    return pd.concat(data,ignore_index=True)

def timing(z,tag,margin):
    out=[]
    for k in SPACES:
        g=lambda key:z[k+'_'+key]
        qr=z.get(k+'_qr',np.zeros(8))
        for i,v in enumerate(FIT):
            t=g('timing')[i].sum(0)
            out.append(dict(tag=tag,GHz=float(z['GHz']),case=tag[0],method=k,variant=v,dof=4*len(g('length')),
                build_cpu=float(z['cpu_s']),build_wall=float(z['wall_s']),build_MiB=float(z['peak_MiB']),
                band_cpu=float(z['band_cpu']),probes_cpu=z['cost'][0],probes_wall=z['cost'][1],
                setup_cpu=g('setup')[:,0].sum(),cpu_s=t[0],elapsed_s=t[1],peak_MiB=g('diag')[i,:,4].max(),
                sweep_cpu=z['sweep'][0],sweep_wall=z['sweep'][1],sweep_MiB=z['sweep'][2],
                qr_cpu=qr[5],qr_wall=qr[6],qr_MiB=qr[7],condition=g('condition').max(),
                retest=g('diag')[i,:,0].max(),scaled=g('diag')[i,:,1].max(),
                stationarity=g('diag')[i,:,2].max(),radiation=g('diag')[i,:,3].max(),
                adjoint=z['adjoint'].max(),seam_project=float(z['projected_error']),
                core_margin_mm=margin[0],inboard_mm=margin[1],tip_mm=margin[2]))
    return pd.DataFrame(out)
def process(folder,tags,make):
    frames=[];costs=[];qr=[]
    for tag in tags:
        with np.load(folder/(tag+'.npz')) as a:z=dict(a)
        margin=audit(z,tag)
        a,b=(reference(tag,g) for g in 'ab')
        frames.append(angles(z,a,b,tag))
        costs.append(timing(z,tag,margin))
        if tag=='D5':
            for k,j,w in [('T12',0,1.),('G12',1,10.)]:
                x=z[k+'_qr']
                qr.append(dict(method=k,sector=j,weight=w,current=x[0],field=x[1],root=x[2],
                               rhs=x[3],rank=x[4],cpu=x[5],elapsed=x[6],MiB=x[7]))
    d=pd.concat(frames,ignore_index=True)
    extra={k:(k,rms) for k in ['inside','body','fin','tipward','ref_held','ref_fin','fit_held','fit_fin']}
    extra.update({k:(k,'median') for k in ['scaled_surface','root_relative','root_fit_relative']})
    tables=results(d,extra)
    tables['timing.csv']=pd.concat(costs,ignore_index=True)
    if qr:tables['qr.csv']=pd.DataFrame(qr)
    for name,v in tables.items():store(folder,name,v,make)
    if make:
        curves(folder,d)
        numbers(folder,d,tables["timing.csv"])
    print('Verified',tags,len(d),'rows, four reference controls, 81 signed harmonics and separate interior and root tests.')
    return d
