"""Shared checks for the full connected conductor. Every table retains all looks."""
from interior import *
import pandas as pd
R13=ROOT/'PO_REVIEW_13'
tags=['plain','w0.1','w1','w10','half']
shape=(72,3,2)
def db(x):return 10*np.log10(4*np.pi*abs(x)**2)
def tile(x):return np.tile(x.reshape(18,3,2),(4,1,1))
def rows():
    return pd.DataFrame(dict(az_deg=np.repeat(np.arange(0,360,5),6),
            el_deg=np.tile(np.repeat([-60,0,60],2),72),pol=np.tile(['VV','HH'],216)))
def save(folder,filename,d,make):
    p=folder/filename
    if make:d.to_csv(p,index=False,compression=dict(method='gzip',mtime=1) if filename.endswith('gz') else None)
    else:pd.testing.assert_frame_equal(pd.read_csv(p),d.reset_index(drop=True),
        check_dtype=False,check_exact=False,rtol=2.e-9,atol=2.e-10)
def table(u,v,spread):
    # u is the comparator. Its peak belongs to the same azimuth cut.
    assert u.shape==v.shape==shape
    d=rows()
    a=db(u)
    d['ref_dBsm']=a.ravel()
    d['level_dBsm']=db(v).ravel()
    d['signed_dB']=d.level_dBsm-d.ref_dBsm
    d['abs_dB']=d.signed_dB.abs()
    d['depth_dB']=(a.max(0)-a).ravel()
    d['bin_dB']=10*np.floor(d.depth_dB/10).astype(int)
    d['phase_deg']=np.angle(v/u,deg=True).ravel()
    d['relative']=abs(v/u-1).ravel()
    d['over3']=d.abs_dB>3.
    d['over_half']=d.abs_dB>.5
    d['control_range_dB']=np.asarray(spread).ravel()
    return d
def pair(records,test,method,ref,trial,spread,before):
    d=table(ref,trial,spread)
    d['test']=test;d['method']=method
    d['baseline_dB']=before.ravel()
    d['gained']=(abs(d.baseline_dB)>3)&~d.over3
    d['lost']=(abs(d.baseline_dB)<=3)&d.over3
    records.append(d)
def summarize(d,extra):
    return d.groupby(['test','method']+extra,sort=False).agg(
        n=('signed_dB','size'),over3=('over3','sum'),gained=('gained','sum'),lost=('lost','sum'),
        over_half=('over_half','sum'),max_dB=('abs_dB','max'),median_dB=('abs_dB','median'),
        max_relative=('relative','max'),max_phase_deg=('phase_deg',lambda x:x.abs().max())).reset_index()
def tables(folder,records,tests,costs,make):
    d=pd.concat(records,ignore_index=True)
    save(folder,'levels.csv.gz',d,make)
    for name,group in [('summary',[]),('cuts',['el_deg','pol']),('depth',['bin_dB'])]:
        save(folder,name+'.csv',summarize(d,group),make)
    z=pd.concat(tests,ignore_index=True)
    save(folder,'tests.csv.gz',z,make)
    save(folder,'residuals.csv',z.groupby(['run','method'],sort=False).agg(
         fit=('inner','mean'),wall_check=('held','mean'),wall_max=('held','max'),
         fin_check=('fin','mean'),fin_max=('fin','max'),surface=('surface','mean'),
         root_mean=('root_change_rel','mean'),root_max=('root_change_rel','max'),
         held_worse=('held_worse','sum'),fin_worse=('fin_worse','sum')).reset_index(),make)
    save(folder,'timing.csv',pd.DataFrame(costs),make)
    return d
def replay(z,y):
    np.testing.assert_array_equal(z['root_ids'],y['root_ids'])
    np.testing.assert_array_equal(z['rule'],y['rule'])
    delta=np.max(abs(y['amp']-z['amp'][0]))
    roots=whole.relative(y['roots'],fft(z['roots'][0],axis=0))
    assert delta<2.e-9 and roots<2.e-7,(delta,roots)
    return dict(return_replay_m=delta,flux_replay_rel=roots,
                plain_cpu_s=float(y['cpu_s']),plain_wall_s=float(y['wall_s']),plain_MiB=float(y['peak_MiB']))
def archive(folder,name):
    z=dict(np.load(folder/(name+'.npz')))
    case,MHz,rule,s=sets[name]
    m=vehicle(name)
    assert z['case']==case and z['name']==name and MHz==z['MHz']
    np.testing.assert_array_equal(z['rule'],rule)
    for k in ['unknowns','panels','root_edges','span_cells']:assert m[-1][k]==z[k]
    np.testing.assert_array_equal(z['az'],np.arange(0,360,5))
    np.testing.assert_array_equal(z['el'],[-60,0,60])
    loc,nfit=locations(name)
    np.testing.assert_allclose(z['loc'],np.vstack([loc,midpoints(m)]),rtol=0,atol=1.e-14)
    assert nfit==z['nfit']
    np.testing.assert_array_equal(z['variants'],VARIANTS)
    np.testing.assert_array_equal(z['amp'],np.tile(z['amp'][:,:18],(1,4,1,1)))
    assert z['amp'].shape==(5,72,3,2) and z['roots'].shape==(5,4,m[-1]['root_edges']//4,108)
    for k in ['amp','bare','roots','current','surface','held','inner','fin','diag','fitdiag','steps']:
        assert np.isfinite(z[k]).all(),k
    for k in ['diag','fitdiag']:assert z[k][:,1].max()<1.e-7
    assert z['herm']<2.e-10 and z['reciprocal']<2.e-10 and z['trace']<1.e-6
    assert z['asym']<1.e-7 and z['root_replay']<1.e-8
    np.testing.assert_array_equal(np.sort(z['ranks'][:,0]),np.arange(96))
    assert z['ranks'][:,2].max()<1.e-8
    assert np.all(z['surface'][0]==0.)
    assert np.all(np.diff(z['surface'][:4],axis=0)>=-1.e-10)
    assert np.all(np.diff(z['inner'][:4],axis=0)<=1.e-9)
    obj=z['surface']**2*int(z['unknowns'])
    for i,w in [(1,.1),(2,1.),(3,10.)]:
        assert np.all(obj[i]<=12*nfit*w*w*(z['inner'][0]**2-z['inner'][i]**2)+1.e-6)
    return z
def audit(folder,name,tests,costs,prior=None):
    z=archive(folder,name)
    assert z['dyadic']<1.e-6 and z['fin_dyadic']<1.e-8
    assert z['nfit']==48 and z['loc'].shape==(85,3)
    assert z['root_edges']==264
    rms=lambda u:np.linalg.norm(u,axis=(0,1))
    for i,t in enumerate(tags):
        d=rows()
        d['run']=name;d['method']=t;d['MHz']=float(z['MHz'])
        for k in ['surface','inner','held','fin']:d[k]=tile(z[k][i]).ravel()
        for k in ['held','fin']:d[k+'_worse']=d[k]>tile(z[k][0]).ravel()
        d['root_change_rel']=tile(rms(z['roots'][i]-z['roots'][0])/rms(z['roots'][0])).ravel()
        d['root_norm']=tile(rms(z['roots'][i])).ravel()
        tests.append(d)
    b=z['build'];s=z['steps'][-1]
    c=dict(run=name,build_cpu_s=b[0],solve_cpu_s=s[0],cpu_s=b[0]+s[0],build_wall_s=b[1],
        solve_wall_s=s[1],wall_s=b[1]+s[1],peak_MiB=max(b[2],s[2]),disk_GB=float(z['disk'])/1.e9,
        max_cnd=z['diag'][:,0].max(),fit_cnd=z['fitdiag'][:,0].max(),max_residual=z['diag'][:,1].max(),
        fit_residual=z['fitdiag'][:,1].max(),max_rank=z['ranks'][:,1].max(),cross_rel=z['ranks'][:,2].max(),
        reciprocal_m=float(z['reciprocal']),zero_trace=float(z['trace']),root_rel=float(z['root_replay']),
        dipole_rel=float(z['dyadic']),fin_rel=float(z['fin_dyadic']),
        gain=np.sqrt(4*z['range_eig'][:,1].max()),sector=z['range_eig'][:,1].argmax())
    if prior is not None:c.update(replay(z,prior))
    costs.append(c)
    return z
def control(case='A'):
    if case=='A':
        x=np.load(R12/'R2/n56.npz')['amp']
        y=np.load(R12/'R7/span24.npz')['amp']
        spread=pd.read_csv(R13/'R4/roots.csv').amp_range_dB.to_numpy().reshape(shape)
    else:
        x=np.load(R13/'R5/F871.npz')['amp']
        y=np.load(R13/'R5/S24.npz')['amp']
        spread=abs(db(x)-db(y))
    assert np.min(spread-abs(db(x)-db(y)))>-1.e-9
    return x,y,spread

def plot(folder,name,test,d,include,title,paired=False):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,2,figsize=(13,13.6),height_ratios=[1.25,1]*3,sharex=True)
    if paired is True:paired=("10 GHz","offset")
    colors=['#175994','#bb4e22','#267851','#7750ae']
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            top,bot=axes[2*i:2*i+2,j]
            sub=d[(d.el_deg==el)&(d.pol==pol)&(d.test==test)]
            for c,(label,t) in zip(colors,include):
                u=sub[sub.method==t]
                assert len(u)==72
                if paired:
                    top.plot(u.az_deg,u.ref_dBsm,color=c,lw=1.6,label=label+" at "+paired[0])
                elif t==include[0][1]:
                    top.plot(u.az_deg,u.ref_dBsm,color='#172736',lw=1.55,label='Plain reference')
                top.plot(u.az_deg,u.level_dBsm,color=c,lw=1.1,ls='--',label=(label+" at "+paired[1] if paired else label))
                bot.plot(u.az_deg,u.signed_dB,color=c,lw=1.2)
            top.set_title(f'{el:+d}°   {pol}',loc='left',size=11)
            bot.axhline(0,lw=.7,color='#526372')
            if bot.get_ylim()[1]>2:bot.axhline(3,lw=.8,color='#c74a41',ls=':')
            if bot.get_ylim()[0]<-2:bot.axhline(-3,lw=.8,color='#c74a41',ls=':')
            for ax,unit in [(top,'Level (dBsm)'),(bot,'Difference (dB)')]:
                ax.grid(alpha=.15);ax.set_ylabel(unit);ax.set_xticks(range(0,361,45));ax.set_xlim(0,360)
                ax.spines[['top','right']].set_visible(False)
            if i==2:bot.set_xlabel('Azimuth (degrees)')
    fig.suptitle(title,y=.988,size=15)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=5,frameon=False,bbox_to_anchor=(.5,.972))
    fig.tight_layout(rect=(0,0,1,.955),h_pad=.8)
    fig.savefig(folder/(name+'.png'),dpi=135)
    plt.close(fig)
