"""Per-look checks and tables from the six coupled archives."""
import sys
from geometry18 import *
from settings import *
sys.path.insert(0,str(R16/'R1'))
from results import observed,save,db,repeat,KEY,pd
from traces import quadlines,model,maps,relative
from spaces import read

def reference(case,tag):
    path=(R17/'R3'/(('mid' if tag=='center' else tag)+'.npz') if case=='A'
          else P.parent/'R2'/(tag+'.npz'))
    with np.load(path) as a:
        assert a['panels']==87840 and a['unknowns']==175584 and a['nfit']==48
        assert abs(a['MHz']/1000-GHZ[tag])<1.e-11
        np.testing.assert_allclose(a['loc'],sites(case),atol=1.e-13,rtol=0)
        np.testing.assert_array_equal(a['rule'],[2,4,6])
        return {k:a[k] for k in ['amp','held','fin','roots','root_ids']}

def rms(y):return np.sqrt(np.mean(y*y))
def tile(a):return np.tile(a.reshape(18,3,2),(4,1,1))
def vector(y):return np.linalg.norm(y,axis=0)
def archive(folder,case,tag):
    with np.load(folder/(tag+'.npz')) as a:z=dict(a)
    assert z['case']==case and z['tag']==tag and z['GHz']==GHZ[tag]
    assert list(z['labels'])==list(SPACES) and list(z['variants'])==list(TESTS)
    drawing_check(z,case)
    np.testing.assert_array_equal(z['loc'],sites(case))
    np.testing.assert_array_equal(np.sort(z['modes']),np.arange(-40,41))
    assert z['window_check']<1.e-12 and z['projected_error']<1.e-9
    assert z['adjoint'].max()<1.e-8 and abs(z['audit'][:,-1]).max()<1.e-9
    assert z['t'].shape==(13104,3,3)
    assert z['incident'].shape==(4,255,108)
    np.testing.assert_allclose((abs(z['incident'].reshape(4,85,3,108))**2).sum((0,2)),1.,atol=1.e-12)
    assert z['cpu_s']>0 and z['sweep'][0]>0
    for k in SPACES:
        g=lambda x:z[k+'_'+x]
        assert g('amp').shape==(len(TESTS),108)
        assert g('energy').shape==(len(TESTS),4,85,108)
        assert (g('energy')>=0).all() and g('commute')<1.e-9
        assert g('diag')[:,:,:4].max()<1.e-5
        assert g('condition').shape==(4,) and np.isfinite(g('condition')).all()
        np.testing.assert_allclose(g('fields').sum(1)+np.broadcast_to(z['fixed'],(18,3,2)).reshape(1,108),g('amp'),atol=1.e-12)
        if case=='A':
            assert g('sector_replay')<2.e-6
            with np.load(R17/'R6'/(tag+'.npz')) as a:
                for name,x,y in [('amp',g('amp')[0],a[k+'_amp'][:18].ravel()),
                                 ('root',g('roots')[0],a[k+'_root'].reshape(168,108))]:
                    assert np.linalg.norm(x-y)<2.e-6*np.linalg.norm(y),name
                np.testing.assert_array_equal(z['ed'],a['ed'])
            with np.load(R17/'R4'/(tag+'.npz')) as a:
                e=a[k+'_E'][1].reshape(37,3,108)
                check=(abs(e)**2).mean(1)
                assert np.linalg.norm(g('energy')[0,0,48:]-check)<1.e-5*np.linalg.norm(check)
        for i,name in enumerate(TESTS):
            w,ids=TESTS[name]
            if i:
                err=3.*g('energy')[i][:,ids,:].sum(1)
                orig=3.*g('energy')[0][:,ids,:].sum(1)
                obj=g('surface')[i]+4*w*w*err
                np.testing.assert_allclose(obj,g('objective')[i],rtol=1.e-8,atol=1.e-11)
                assert np.all(obj<=4*w*w*orig*(1.+1.e-5)+1.e-12)
        if tag=='center' and k in ('T8','G12'):
            assert max(g('qr')[:4])<1.e-5 and g('qr')[4]==len(g('length'))
    return z

def costs(z,tag,case):
    rows=[]
    for k in SPACES:
        get=lambda n:z[k+'_'+n]
        qr=z.get(k+'_qr',np.zeros(8))
        timing=get('timing').sum(1)
        diag=get('diag')
        for n,key in enumerate(TESTS):
            rows.append(dict(case=case,tag=tag,GHz=GHZ[tag],method=k,variant=key,dof=4*len(get('length')),
                build_cpu=z['cpu_s'].item(),build_wall=z['wall_s'].item(),build_MiB=z['peak_MiB'].item(),
                probes_cpu=z['cost'][0],probes_wall=z['cost'][1],setup_cpu=get('setup')[:,0].sum(),
                cpu_s=timing[n,0],elapsed_s=timing[n,1],peak_MiB=diag[n,:,4].max(),
                space_cpu=get('total')[0],space_wall=get('total')[1],
                sweep_cpu=z['sweep'][0],sweep_wall=z['sweep'][1],sweep_MiB=z['sweep'][2],
                qr_cpu=qr[5],qr_wall=qr[6],qr_MiB=qr[7],condition=get('condition').max(),
                retest=diag[n,:,0].max(),scaled=diag[n,:,1].max(),stationarity=diag[n,:,2].max(),
                radiation=diag[n,:,3].max(),forward=z['adjoint'].max(),
                min_length=get('length').min(),max_length=get('length').max()))
    return pd.DataFrame(rows)

def levels(z,tag,case,r,qxyz):
    # Same root location and direction on A and C. Their quadrilateral
    # arm indexing is independently checked in the reference generator.
    T=maps(z['root_xyz'],'A',False,18,True)
    W=maps(qxyz,'A',False,18,False)
    plain,fit=r['amp'][[0,2]]
    plain_root=W@r['roots'][0].reshape(264,108)
    fit_root=W@r['roots'][2].reshape(264,108)
    frames=[]
    for k in SPACES:
        get=lambda n:z[k+'_'+n]
        for i,key in enumerate(TESTS):
            a=tile(get('amp')[i])
            x=observed(a,plain)
            x['case']=case;x['method']=k;x['variant']=key
            x['tag']=tag;x['GHz']=GHZ[tag]
            x['real_m']=a.real.ravel();x['imag_m']=a.imag.ravel()
            x['fit_dBsm']=db(fit).ravel()
            x['fit_delta_dB']=x.level_dBsm-x.fit_dBsm
            x['fit_miss']=x.fit_delta_dB.abs()>3
            x['five_range_dB']=np.ptp(db(r['amp']),axis=0).ravel()
            x['fit_span_dB']=abs(x.ref_dBsm-x.fit_dBsm)
            x['five_close']=x.five_range_dB<=.5
            x['both_miss']=x.over3&x.fit_miss
            x['both_pass']=~(x.over3|x.fit_miss)
            x['root_plain']=repeat(relative(T@get('roots')[i],plain_root))
            x['root_fit']=repeat(relative(T@get('roots')[i],fit_root))
            x['root_step']=repeat(relative(get('roots')[i],get('roots')[0]))
            e=get('energy')[i].sum(0)
            for name,(p,q) in dict(ZONES,all_body=(0,48),fin=(79,85)).items():
                x[name]=repeat(np.sqrt(e[p:q].mean(0)))
            for n0,n1 in [('body','held'),('fin','fin')]:
                x['ref_'+n0]=repeat(r[n1][0])
                x['fit_'+n0]=repeat(r[n1][2])
            x['scaled_surface']=repeat(np.sqrt(get('surface')[i].sum(0)/get('base_surface').sum(0)))
            if i==0:base=x.copy()
            x['original_dBsm']=base.level_dBsm
            x['original_error_dB']=base.delta_dB
            x['original_depth_dB']=base.ref_dBsm.groupby([base.el_deg,base.pol]).transform('max')-base.ref_dBsm
            x['trial_depth_dB']=base.level_dBsm.groupby([base.el_deg,base.pol]).transform('max')-base.level_dBsm
            x['shift_dB']=x.level_dBsm-base.level_dBsm
            x['shift_over3']=abs(x.shift_dB)>3
            x['gain']=base.over3&~x.over3
            x['loss']=~base.over3&x.over3
            x['fit_gain']=base.fit_miss&~x.fit_miss
            x['fit_loss']=~base.fit_miss&x.fit_miss
            for name in ['body','fin','tipward','root_fit','root_plain']:
                x[name+'_better']=x[name]<base[name]
            x['closer']=x.abs_dB<base.abs_dB
            x['both_inside']=x.body_better&(x.tipward_better if key=='near' else x.fin_better)
            x['joint']=x.closer&x.both_inside
            x['inside_worse_level']=x.both_inside&~x.closer
            x['joint_gain']=x.gain&x.both_inside
            x['joint_loss']=x.loss&x.both_inside
            frames.append(x)
    return pd.concat(frames,ignore_index=True)

def summary(d,by):
    agg=dict(n=('az_deg','size'),median_dB=('abs_dB','median'),max_dB=('abs_dB','max'),
        max_shift=('shift_dB',lambda x:x.abs().max()),surface=('scaled_surface','median'),
        root=('root_plain','median'),vs_fit=('root_fit','median'),root_change=('root_step','median'))
    for k in ('over_half over3 fit_miss both_miss both_pass gain loss fit_gain fit_loss shift_over3 '
              'body_better fin_better tipward_better root_fit_better root_plain_better closer both_inside '
              'joint inside_worse_level joint_gain joint_loss').split():
        agg[k]=(k,'sum')
    for k in 'body fin inboard tipward all_body ref_body fit_body ref_fin fit_fin'.split():agg[k]=(k,rms)
    return d.groupby(['case','tag','GHz','method','variant']+by,sort=False).agg(**agg).reset_index()

def refine(d,case):
    """Repeat center decisions with a span refinement on the independent mesh."""
    path=R15/'R5/fine.npz' if case=='A' else P.parent/'R2/S24.npz'
    with np.load(path) as r:
        assert r['case']==case and r['panels']==89952 and r['unknowns']==179808
        assert r['MHz']==10000 and r['nfit']==48
        np.testing.assert_array_equal(r['variants'][[0,2]],[[0,0],[1,1]])
        a,b=db(r['amp'][[0,2]]).reshape(2,432)
    q=d[d.tag=='center'].reset_index(drop=True)
    x=q[KEY+['case','tag','GHz','method','variant','bin_dB','depth_dB','level_dBsm','original_dBsm']].copy()
    stats={}
    labels=['Q16','fit16','Q24','fit24']
    for k,v in zip(labels,[q.ref_dBsm,q.fit_dBsm,np.tile(a,len(q)//432),np.tile(b,len(q)//432)]):
        x[k+'_dBsm']=v
        x[k+'_depth_dB']=x.groupby(['method','variant','pol','el_deg'])[k+'_dBsm'].transform('max')-v
        x[k+'_delta_dB']=x.level_dBsm-v
        bad=abs(x[k+'_delta_dB'])>3
        prev=abs(x.original_dBsm-v)>3
        for m,w in [('miss',bad),('gain',prev&~bad),('loss',~prev&bad)]:
            field=k+'_'+m
            x[field]=w
            stats[field]=(field,'sum')
    np.testing.assert_array_equal(x.Q16_miss,q.over3)
    np.testing.assert_array_equal(x.fit16_miss,q.fit_miss)
    x['four_range_dB']=np.ptp(x[[k+'_dBsm' for k in labels]].values,axis=1)
    x['four_close']=x.four_range_dB<=.5
    bad=x[[k+'_miss' for k in labels]]
    x['always_pass']=~bad.any(axis=1)
    x['always_miss']=bad.all(axis=1)
    x['split']=~(x.always_pass|x.always_miss)
    x['close_miss']=x.four_close&x.always_miss
    for k in ['four_close','always_pass','always_miss','split','close_miss']:stats[k]=(k,'sum')
    y=x.groupby(['case','GHz','method','variant'],sort=False).agg(n=('pol','size'),**stats)
    return x,y.reset_index()

def report(folder,case,make):
    from sector18 import audit
    data=[];times=[];qr=[];store=[];sectors=[]
    for tag in GHZ:
        z=archive(folder,case,tag)
        sectors.append(audit(z,case,tag))
        r=reference(case,tag)
        qxyz=quadlines(model.vehicle('standard'),r['root_ids'])
        if not store:base=z
        for key in ['t','ed','root','root_xyz','sides','points','ratio','mask','loc']:
            np.testing.assert_array_equal(base[key],z[key])
        store.append(z['GHz'])
        data.append(levels(z,tag,case,r,qxyz))
        times.append(costs(z,tag,case))
        if tag=='center':
            for k,j in [('T8',0),('G12',1)]:
                x=z[k+'_qr']
                qr.append(dict(case=case,method=k,sector=j,current=x[0],field=x[1],root=x[2],rhs=x[3],
                               rank=x[4],cpu=x[5],elapsed=x[6],MiB=x[7]))
    d=pd.concat(data,ignore_index=True)
    f={'levels.csv.gz':d,'timing.csv':pd.concat(times,ignore_index=True),'qr.csv':pd.DataFrame(qr)}
    for name,by in [('summary',[]),('depth',['bin_dB']),('cuts',['el_deg','pol']),('region',['region'])]:
        f[name+'.csv']=summary(d,by)
    f['sectors.csv']=pd.concat(sectors,ignore_index=True)
    f['center_refinement.csv.gz'],f['refinement.csv']=refine(d,case)
    f['stable.csv']=summary(d[d.five_close],[])
    for name,v in f.items():
        assert np.isfinite(v.select_dtypes('number')).all().all(),name
        save(folder,name,v,make)
    if make:
        import appendix18
        appendix18.write(folder,case,f)
        from plots18 import figures
        figures(folder,case,d)
    print('Verified',case,len(d),'levels, three frequencies, all sectors and two full-size QR comparisons.')
