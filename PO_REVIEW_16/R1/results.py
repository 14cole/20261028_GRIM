"""Audit the frozen systems and build per-look comparisons at every level."""
import pandas as pd
from spaces import *
from traces import operators,measures,norm,relative,repeat
KEY=['az_deg','el_deg','pol']
REF=['F871','S24','fit_F871','fit_S24']
def db(z):return 10*np.log10(4*np.pi*abs(z)**2)
def save(folder,name,d,make):
    dest=folder/name
    if make:d.to_csv(dest,index=False,compression=dict(method='gzip',mtime=1) if name.endswith('gz') else None)
    pd.testing.assert_frame_equal(pd.read_csv(dest),d.reset_index(drop=True),check_dtype=False,
                                  rtol=1.e-8,atol=1.e-9,check_exact=False)
def base():
    return pd.DataFrame(dict(az_deg=np.repeat(np.arange(0,360,5),6),
        el_deg=np.tile(np.repeat([-60,0,60],2),72),pol=np.tile(['VV','HH'],216),
        GHz=10.,region=np.tile(['oblique']*2+['broadside']*2+['oblique']*2,72)))
def observed(v,r):
    d=base();a=db(r)
    d['ref_dBsm']=a.ravel();d['level_dBsm']=db(v).ravel()
    d['delta_dB']=d.level_dBsm-d.ref_dBsm
    d['abs_dB']=d.delta_dB.abs()
    d['depth_dB']=(a.max(0)-a).ravel()
    d['bin_dB']=10*(d.depth_dB//10).astype(int)
    d['relative']=abs(v/r-1).ravel()
    d['phase_deg']=np.angle(v/r,deg=True).ravel()
    d['over_half']=d.abs_dB>.5;d['over3']=d.abs_dB>3
    return d
def audit(z,case,half,grids=None):
    if grids is None:grids=list(GRIDS)
    assert z['N']==19752 and z['ed'].shape==(13104,3) and z['sides'].shape==(2232,4,3)
    assert len(z['root'])==len(z['root_xyz'])==168
    np.testing.assert_array_equal(z['az'],np.arange(0,360,5))
    np.testing.assert_array_equal(z['el'],[-60,0,60])
    assert z['projected_error']<1.e-9 and z['window_check']<1.e-12
    assert peak(z['audit'][:,-1])<1.e-9 and np.all(np.isfinite(z['diag']))
    assert peak(z['diag'][:,:,1:])<1.e-8 and z['diag'][:,:,0].min()>1.
    assert z['body_cond']>1 and z['assembly']>0
    assert set(z['labels'])=={k+g for k in MODES for g in grids}
    # Verify every sign and every coordinate on an independent geometric drawing.
    shape_check(z,case,half)
    for k in MODES:
        E,maps,checks=basis(z,k)
        for g in grids:
            label=k+g
            i=list(z['labels']).index(label)
            s=z['stats'][i]
            assert s[0]==maps[g][1].sum() and s[1]<1.e-9 and s[4]>0
            np.testing.assert_allclose(s[2:4],checks[g],atol=1.e-12)
            a=z[label+'_amp'];r=z[label+'_root']
            assert a.shape==(72,3,2) and r.shape==(168,18,3,2)
            np.testing.assert_array_equal(a,np.tile(a[:18],(4,1,1)))
            assert all(np.isfinite(z[label+'_'+x]).all() for x in ['root','amp','orthogonal'])

def shape_check(z,case,half):
    import importlib.util as util
    # Use only the panel ordering and signed boundary routines from R15.
    spec=util.spec_from_file_location('check16',R15/'R6/geometry.py')
    geo=util.module_from_spec(spec);spec.loader.exec_module(geo)
    F=geo.lattice(case,12)
    u=np.arange(13)/12
    r=.1016
    for a in range(4):
        theta=np.deg2rad(geo.DRAWING[case][0]+a*90)
        # Rebuild the 3D drawing in SI units. Move every root point on
        # its own radial ray, and each tip along the central radial ray.
        root=F[a,0].copy()
        tip=F[a,-1].copy()
        root[:,:,:2]*=(1+(root[:,:,2]/.254-1)/(6 if half else 3))[:,:,None]
        tip[:,:,:2]-=r*.5/(6 if half else 3)*np.cos(np.pi/96)*np.array([np.cos(theta),np.sin(theta)])
        F[a]=(1-u[:,None,None,None])*root+u[:,None,None,None]*tip
    s=geo.panels(F)
    np.testing.assert_allclose(s,z['sides'],atol=1.e-12,rtol=0)
    np.testing.assert_allclose(geo.boundary(s),z['root_xyz'],atol=1.e-10,rtol=0)
    v,w=z['ratio']
    np.testing.assert_allclose(s[:,0]+v[:,None]*(s[:,2]-s[:,0]),z['points'][0],rtol=0,atol=1.e-12)
    np.testing.assert_allclose(s[:,1]+w[:,None]*(s[:,3]-s[:,1]),z['points'][1],rtol=0,atol=1.e-12)
    e=z['ed'][z['mask']].reshape(-1,4,3)[:,:,2]
    root=e[~np.isin(e,-e)]
    np.testing.assert_array_equal(np.sort(root),np.sort(z['root']))

def costs(z,case):
    out=[]
    for label,s,d in zip(z['labels'],z['stats'],z['diag']):
        dof,commute,nesting,divergence,cpu,wall,mem=s
        out.append(dict(case=case,method=label,dof=int(dof),build_cpu_s=float(z['cpu_s']),
            build_elapsed_s=float(z['wall_s']),build_MiB=float(z['peak_MiB']),
            extra_cpu_s=cpu,extra_elapsed_s=wall,projection_MiB=mem,
            entire_sweep_cpu_s=z['projection_cost'][0],entire_sweep_elapsed_s=z['projection_cost'][1],
            total_MiB=max(z['peak_MiB'].item(),z['projection_cost'][2]),sector_mapping=commute,
            nesting=nesting,flux_balance=divergence,condition=d[:,0].max(),solve=d[:,1].max(),
            retest=d[:,2].max(),band_projection=float(z['projected_error']),
            transfer_error=peak(z['audit'][:,-1]),body_condition=float(z['body_cond'])))
    return pd.DataFrame(out)
def levels(z,case,half):
    ref,ops=operators(z['root_xyz'],case,half)
    if not half:
        hist=pd.read_csv(R15/'R1/levels.csv.gz')
        hist=hist[hist.method=='T'].reset_index(drop=True)
        pd.testing.assert_frame_equal(hist[KEY],base()[KEY])
        np.testing.assert_allclose(hist.ref_dBsm,db(ref['F871']).ravel(),atol=1.e-8,rtol=0)
    out=[]
    for label in z['labels']:
        a=z[label+'_amp']
        d=observed(a,ref['F871'])
        d['case']=case;d['method']=label
        d['real_m']=a.real.ravel();d['imag_m']=a.imag.ravel()
        d['orthogonal']=repeat(z[label+'_orthogonal'])
        for k in REF:
            d[k+'_dBsm']=db(ref[k]).ravel()
            d[k+'_dB']=d.level_dBsm-d[k+'_dBsm']
            d[k+'_miss']=abs(d[k+'_dB'])>3
        d['span_dB']=d.S24_dBsm-d.F871_dBsm
        d['span_ok']=abs(d.span_dB)<=.5
        d['four_range_dB']=np.ptp(d[[k+'_dBsm' for k in REF]].to_numpy(),axis=1)
        d['four']=d.four_range_dB<=.5
        d['four_miss']=d[[k+'_miss' for k in REF]].all(axis=1)
        d['four_pass']=~d[[k+'_miss' for k in REF]].any(axis=1)
        if not half:
            d['eight_range_dB']=hist.eight_range_dB;d['eight']=hist.eight;d['components']=hist.components
        for k,u in measures(z[label+'_root'],ops).items():d[k]=u
        out.append(d)
    return pd.concat(out,ignore_index=True)

def transitions(z,case,lev):
    out=[]
    for k in MODES:
        pairs=list(dict.fromkeys([(a,b) for c in PATHS for a,b in zip(c,c[1:])]+[('8','8c'),('10','10c')]))
        for g,h in pairs:
            if not all(k+i in z['labels'] for i in [g,h]):continue
            a,b=k+g,k+h
            p=lev[lev.method==a].reset_index(drop=True);q=lev[lev.method==b].reset_index(drop=True)
            d=observed(z[b+'_amp'],z[a+'_amp'])
            d['case']=case;d['first']=a;d['second']=b
            d['root_rel']=repeat(relative(z[b+'_root'],z[a+'_root']))
            d['first_error_dB']=p.delta_dB;d['second_error_dB']=q.delta_dB
            d['gained']=p.over3&~q.over3;d['lost']=~p.over3&q.over3
            d['root_better']=q.F871_r18<p.F871_r18
            d['level_better']=q.abs_dB<p.abs_dB
            d['root_above10']=d.root_rel>.10
            d['level_close_root_far']=(d.abs_dB<=.5)&d.root_above10
            out.append(d)
    return pd.concat(out,ignore_index=True)
def screening(z,case,lev):
    out=[]
    for k in MODES:
        for path,c in zip(['ends','center'],PATHS):
            if not all(k+g in z['labels'] for g in c):continue
            d=lev[lev.method==k+'12'].copy()
            a=np.stack([db(z[k+g+'_amp']).ravel() for g in c])
            r=np.stack([z[k+g+'_root'] for g in c])
            e=abs(a-d.ref_dBsm.to_numpy())
            dr=np.stack([repeat(relative(y,x)) for x,y in zip(r,r[1:])])
            steps=abs(np.diff(a,axis=0))
            d['path']=path
            d['all_improve']=(np.diff(e,axis=0)<0).all(axis=0)
            d['step_shrinks']=(np.diff(steps,axis=0)<0).all(axis=0)
            d['root_step_shrinks']=(np.diff(dr,axis=0)<0).all(axis=0)
            d['last_range']=np.ptp(a[-3:],axis=0)
            d['last_root']=dr[-2:].max(0)
            d['settled']=d.last_range<=.5
            d['joint_ok']=d.settled&(d.last_root<=.1)
            d['false_level']=d.settled&d.over3
            d['false_joint']=d.joint_ok&d.over3
            d['close_wrong_root']=d.settled&(d.F871_r18>.5)
            out.append(d)
    return pd.concat(out,ignore_index=True)
def group(d,by,mode):
    summary=dict(n=('az_deg','size'),over3=('over3','sum'),over_half=('over_half','sum'),
        median_dB=('abs_dB','median'),worst_dB=('abs_dB','max'))
    if mode=='level':
        summary.update(miss24=('S24_miss','sum'),miss_fit16=('fit_F871_miss','sum'),
            miss_fit24=('fit_S24_miss','sum'),all_miss=('four_miss','sum'),all_pass=('four_pass','sum'),
            root2=('F871_r2','median'),root18=('F871_r18','median'),fit_root18=('fit_F871_r18','median'),
            span_root18=('plain_span_r18','median'),full_residual=('orthogonal','median'))
    elif mode=='step':
        summary.update(gain=('gained','sum'),loss=('lost','sum'),level_improves=('level_better','sum'),
            root_improves=('root_better','sum'),median_root=('root_rel','median'),max_root=('root_rel','max'),
            root_above10=('root_above10','sum'),level_close_root_far=('level_close_root_far','sum'))
    else:
        for col in ['all_improve','step_shrinks','root_step_shrinks','settled','joint_ok','false_level',
                    'false_joint','close_wrong_root']:summary[col]=(col,'sum')
    return d.groupby(by,sort=False).agg(**summary).reset_index()
def report(folder,lev,p,s,timing,make):
    save(folder,"endpoints.csv",endpoints(lev),make)
    for name,d in [('levels.csv.gz',lev),('changes.csv.gz',p),('screen.csv.gz',s),('timing.csv',timing)]:
        save(folder,name,d,make)
    for mode,d,keys in [('level',lev,['case','method']),('step',p,['case','first','second']),
                        ('screen',s,['case','method','path'])]:
        for suffix,x in [('',[]),('_cuts',['el_deg','pol']),('_depth',['bin_dB'])]:
            save(folder,mode+suffix+'.csv',group(d,keys+x,mode),make)
    tabs=[]
    for label in ['span_ok','four','eight','components']:
        if label not in lev:continue
        d=group(lev[lev[label]],['case','method'],'level')
        d['selection']=label
        tabs.append(d)
    save(folder,'selected.csv',pd.concat(tabs,ignore_index=True),make)

def replay(z,path):
    r=np.load(path);rows=[]
    for key in ['root_xyz','points','sides','ratio']:np.testing.assert_array_equal(z[key],r[key])
    for k in MODES:
        row=dict(space=k)
        for v in ['root','amp']:
            a=z[k+'12_'+v];b=r[k+'_'+v]
            row[v+'_rel']=np.linalg.norm(a-b)/np.linalg.norm(b)
            row[v+'_max']=peak(a-b)
            assert row[v+'_rel']<1.e-7
        rows.append(row)
    return pd.DataFrame(rows)

def endpoints(lev):
    rows=[]
    for case,u in lev.groupby('case',sort=False):
        for b,x in u.groupby('method',sort=False):
            if not b.endswith('12'):continue
            for a in ['T12','L12','G12',b[0]+'3',b[0]+'6']:
                if a==b:continue
                y=u[u.method==a].reset_index(drop=True)
                v=x.reset_index(drop=True)
                pd.testing.assert_frame_equal(y[KEY],v[KEY])
                for group in ['all','broadside','oblique','span_ok','four','eight','components']:
                    if group=='all':take=np.ones(len(v),bool)
                    elif group in ['broadside','oblique']:take=v.region==group
                    elif group in v:take=v[group]
                    else:continue
                    p,q=y[take],v[take]
                    r=dict(case=case,first=a,second=b,selection=group,n=len(q),
                        root_median=q.F871_r18.median(),root2_median=q.F871_r2.median(),
                        reference_step=q.plain_span_r18.median(),reference_fit=q.fit_shift_r18.median(),
                        fit_step=q.fit_span_r18.median(),root_fit_median=q.fit_F871_r18.median(),
                        cosine=q.F871_inphase18.median(),reference_half=(q.F871_r18>.5).sum(),
                        pass_root_far=((q.F871_r18>.5)&~q.over3).sum(),
                        root_gain=(q.F871_r18<p.F871_r18).sum(),
                        level_gain=(q.abs_dB<p.abs_dB).sum(),
                        opposite=((q.F871_r18<p.F871_r18)!=(q.abs_dB<p.abs_dB)).sum(),
                        moved=((p.level_dBsm-q.level_dBsm).abs()>3).sum())
                    for k in REF:
                        last=q[k+'_miss'];prior=p[k+'_miss']
                        r[k+'_before']=prior.sum()
                        r[k+'_after']=last.sum()
                        r[k+'_gain']=(prior&~last).sum()
                        r[k+'_loss']=(~prior&last).sum()
                    rows.append(r)
    return pd.DataFrame(rows)
