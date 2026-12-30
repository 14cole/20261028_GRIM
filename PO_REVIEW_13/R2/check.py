"""Check order-six amplitudes against complete, independently saved modal sweeps."""
from modes import np,HERE,PREV,EL,MHz,sys,mf
import pandas as pd
AZ=np.arange(0,360,5)
POL=['VV','HH']
TAGS=['C12','E12','M16']
def db(v):return 10*np.log10(4*np.pi*abs(v)**2)
def phase(x,y):return np.angle(x/y,deg=True)

def load():
    val={};stats=[];replays=[]
    for name in TAGS:
        with np.load(HERE/(name+'.npz')) as d:
            np.testing.assert_array_equal(d['MHz'],MHz)
            np.testing.assert_array_equal(d['el'],EL)
            assert d['order']==6 and (d['cond']>=1.).all() and (d['residual']<1.e-9).all()
            x=d['amp']
            assert x.shape==(len(MHz),3,2) and np.isfinite(x).all()
            val[name]=x
            if name.startswith('M'):
                g=int(name[1:])
                profile=mf.profile('hull',.82*mf.C0/10,g)
                np.testing.assert_array_equal(d['nodes'],profile)
                assert np.all(d['n']==len(profile)*8)
                if name=='M16':
                    saved={10000:'R1/rim16',10001:'R6/finer'}
            else:
                tag=name[0].lower()+'fie'
                p=int(name[1:])
                with np.load(PREV/f'R2/{tag}_10_{p}.npz') as z:
                    np.testing.assert_array_equal(d['nodes'],z['points'])
                assert np.all(d['n']==len(d['nodes']))
                saved={10000:f'R2/{tag}_10_{p}'}
            for f,path in saved.items():
                with np.load(PREV/(path+'.npz')) as z:
                    old=z['modes' if name.startswith('M') else 'increments'][6]
                    y=x[MHz==f][0]
                    replays.append(dict(name=name,MHz=f,old=path,maximum_m=abs(y-old).max(),
                        maximum_dB=abs(db(y)-db(old)).max(),maximum_deg=abs(phase(y,old)).max()))
                    np.testing.assert_allclose(y,old,atol=1.e-10,rtol=1.e-9)
            for j,f in enumerate(MHz):
                stats.append(dict(name=name,MHz=f,n=d['n'][j],order=6,
                    **{k:d[k][j] for k in ['cond','residual','cpu_s','wall_s','peak_MiB']}))
    with np.load(HERE/'C12.npz') as a,np.load(HERE/'E12.npz') as b:
        for key in ['cpu_s','wall_s','peak_MiB','nodes','n','dim']:
            np.testing.assert_array_equal(a[key],b[key])
        assert np.all(a['dim']==2036) and np.all(a['n']==1020)
    return val,pd.DataFrame(stats),pd.DataFrame(replays)

def compare(arr,fs,ref_name,scope):
    ref=arr[ref_name]
    center=np.flatnonzero(fs==10000)[0]
    dep=db(ref).max(axis=1,keepdims=True)-db(ref)
    assert dep.min()>=0.
    levels=np.stack([db(x) for x in arr.values()])
    span=np.ptp(levels,axis=0)
    spread=np.max([abs(phase(x,y)) for x in arr.values() for y in arr.values()],axis=0)
    rows=[]
    for tag,x in arr.items():
        for j,f in enumerate(fs):
            for k,el in enumerate(EL):
                for l,pol in enumerate(POL):
                    d=(j,k,l)
                    r=ref[d];s=x[d]
                    depth=dep[d]
                    delta=db(s)-db(r)
                    change=db(s)-db(x[center,k,l])
                    base=db(r)-db(ref[center,k,l])
                    step=j>0 and fs[j]-fs[j-1]==.25
                    rows.append(dict(scope=scope,method=tag,MHz=f,GHz=f/1000,az_deg=0,el_deg=el,pol=pol,
                        depth_dB=depth,depth_bin=int(depth//10)*10,ref_dBsm=db(r),dBsm=db(s),delta_dB=delta,
                        phase_deg=phase(s,r),abs_mm=1000*abs(s-r),ref_re_m=r.real,ref_im_m=r.imag,
                        re_m=s.real,im_m=s.imag,range_dB=span[d],range_deg=spread[d],
                        change_dB=change,ref_change_dB=base,change_error_dB=change-base,
                        change_deg=phase(s,x[center,k,l]),miss=abs(delta)>3,
                        step_dB=db(s)-db(x[j-1,k,l]) if step else np.nan,
                        step_deg=phase(s,x[j-1,k,l]) if step else np.nan))
    return pd.DataFrame(rows)

def totals(val):
    fs=np.array([9999,10000,10001])
    base=[];coef=[];mag=[]
    for f,path,t in zip(fs,['R6/cfie_9.999','R2/cfie_10_8','R6/cfie_10.001'],
                         ['R6/mfie_9.999','R1/rim12','R6/mfie_10.001']):
        with np.load(PREV/(path+'.npz')) as z:
            assert abs(z['GHz']*1000-f)<1.e-6
            np.testing.assert_allclose(z['amp'][0],z['increments'].sum(0),atol=1.e-12)
            base.append(z['amp'][0]);coef.append(z['increments'][6])
        with np.load(PREV/(t+'.npz')) as z:
            assert abs(z['GHz']*1000-f)<1.e-6
            mag.append(z['amp'])
    x=np.stack(base)
    rem=x-np.stack(coef)
    data={'original':x,'full_M12':np.stack(mag)}
    for name,v in val.items():
        data['insert_'+name]=rem+v[np.isin(MHz,fs)]
    rows=compare(data,fs,'original','total')
    # Spread of the complete fields uses only the two actual complete solves.
    for k in ['range_dB','range_deg']:
        orig=rows.loc[rows.method=='full_M12','delta_dB' if k=='range_dB' else 'phase_deg']
        rows[k]=np.tile(abs(orig).to_numpy(),len(data))
    return rows

def sensitivity(val):
    # Same-frequency controls from R11. At 10.001 GHz two upper-resolution
    # magnetic sweeps provide a check of both corner and meridian changes.
    extra=[('C8','R6/cfie_9.999',9999),('C8','R2/cfie_10_8',10000),('C8','R6/cfie_10.001',10001),
           ('M12','R6/mfie_9.999',9999),('M12','R1/rim12',10000),('M12','R6/mfie_10.001',10001),
           ('E8','R2/efie_10_8',10000),('M20','R6/tip20',10001),('M16_p10','R6/order16',10001)]
    out=[]
    for name,path,f in extra:
        with np.load(PREV/(path+'.npz')) as z:
            assert abs(z['GHz']*1000-f)<1.e-6
            mag=name.startswith('M')
            x=z['modes' if mag else 'increments'][6]
            if mag:
                n=int(z['n']);cond=z['diag'][6,0]
            else:
                n=len(z['points']);cond=z['condition_by_mode'][6]
            c=val['C12'][MHz==f][0]
            m=val['M16'][MHz==f][0]
            for i,e in enumerate(EL):
                for j,pol in enumerate(POL):
                    r=c[i,j];b=m[i,j];y=x[i,j]
                    out.append(dict(method=name,file=path,MHz=f,n=n,cond=cond,el_deg=e,pol=pol,
                        dBsm=db(y),C12_dBsm=db(r),C12_delta_dB=db(y)-db(r),C12_phase_deg=phase(y,r),
                        C12_mm=1000*abs(y-r),M16_dBsm=db(b),M16_delta_dB=db(y)-db(b),
                        M16_phase_deg=phase(y,b),M16_mm=1000*abs(y-b),depth_dB=db(c[:,j]).max()-db(c[:,j])[i]))
    return pd.DataFrame(out)

def expanded(df):
    d=df.loc[df.index.repeat(len(AZ))].reset_index(drop=True)
    d['az_deg']=np.tile(AZ,len(df))
    return d

def report(d,by):
    def largest(x):return abs(x).max()
    return d.groupby(by).agg(n=('miss','size'),over3=('miss','sum'),max_dB=('delta_dB',largest),
        max_deg=('phase_deg',largest),max_mm=('abs_mm','max'),max_change_dB=('change_dB',largest),
        max_change_deg=('change_deg',largest),max_step_dB=('step_dB',largest),
        max_step_deg=('step_deg',largest),change_error=('change_error_dB',largest),
        max_spread_dB=('range_dB','max'),max_spread_deg=('range_deg','max')).reset_index()

def comparison(cuts):
    # Compare each noncentral row to the same method at the center.
    x=cuts[cuts.MHz!=10000].copy()
    center=cuts.loc[cuts.MHz==10000,['method','el_deg','pol','dBsm','ref_dBsm','depth_dB']]
    center=center.rename(columns={k:'center_'+k for k in ['dBsm','ref_dBsm','depth_dB']})
    x=x.merge(center,on=['method','el_deg','pol'],validate='many_to_one')
    np.testing.assert_allclose(x.dBsm-x.center_dBsm,x.change_dB,atol=1.e-12)
    np.testing.assert_allclose(x.ref_dBsm-x.center_ref_dBsm,x.ref_change_dB,atol=1.e-12)
    x['change_miss']=abs(x.change_error_dB)>3.
    return x

def main(generate):
    val,stats,verify=load()
    cuts=compare(val,MHz,'C12','pair')
    combined=totals(val)
    extras=sensitivity(val)
    unique=pd.concat([cuts,combined],ignore_index=True)
    levels=expanded(unique)
    shifts=pd.concat([comparison(cuts),comparison(combined)],ignore_index=True)
    summary=report(levels,['scope','method'])
    depth=report(levels,['scope','method','depth_bin'])
    byfreq=report(levels,['scope','method','MHz'])
    bycut=report(levels,['scope','method','el_deg','pol'])
    assert len(levels)==(len(TAGS)*len(MHz)+len(combined)//6)*432
    assert np.all(np.isfinite(levels[['dBsm','delta_dB','phase_deg','range_dB']]))
    for filename,df in [('refinement.csv',extras),('timing.csv',stats),('replay.csv',verify),('levels.csv.gz',levels),
                        ('frequency.csv',byfreq),('channels.csv',bycut),('shifts.csv',shifts),('summary.csv',summary),('depth.csv',depth),('cuts.csv',unique)]:
        if generate or 'tables' in sys.argv[1:]:df.to_csv(HERE/filename,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(HERE/filename),df,check_dtype=False,atol=1.e-10,rtol=1.e-9)
    if generate:
        from charts import chart,sweep
        chart(expanded(cuts),TAGS,'pair')
        chart(expanded(combined),combined.method.unique(),'total')
        sweep(cuts,stats,TAGS)
        print(summary.round(5).to_string(index=False))
    print(f'Verified {len(val)} sweeps, {len(verify)} replays, {len(unique)} distinct comparisons and {len(levels)} azimuth samples.')
if __name__=='__main__':main('generate' in sys.argv[1:])
