"""Cross-validate projected frequency scans with direct quadrature and smooth pairs."""
from scan import HERE,R1,NODES,field
import numpy as np
import pandas as pd
import sys
sys.path.insert(0,str(field.R12/'R2'))
import analyze as a

def smooth():
    s=[np.load(HERE.parent/f'R2/{tag}.npz') for tag in ['C12','E12','M16']]
    p=np.load(HERE/'peak.npz')
    samples=np.r_[s[0]['MHz'],p['MHz']]
    val=np.concatenate([np.stack([z['amp'] for z in s]),p['amp'][:,None]],axis=1)
    assert p['MHz']==10000.028 and p['order']==6 and val.shape==(3,12,3,2)
    return dict(zip(samples,val.transpose(1,0,2,3)))

def direct(rule,f):
    folder=R1 if f==10000 else HERE
    d=np.load(folder/f'p{rule}_{f:.10g}.npz')
    assert d['MHz']==f and d['sym']<1.e-10 and d['diag'][1]<1.e-9
    np.testing.assert_array_equal(d['order'],list(map(int,str(rule))))
    return d

def sweep(order):
    z=np.load(HERE/f'scan{order}.npz')
    assert int(z['order'])==order and z['matrix_error']<1.e-9 and max(z['test'])<1.e-6
    assert np.all(np.diff(z['MHz'])>0) and z['diag'][:,1].max()<1.e-9
    assert np.isfinite(z['amp']).all() and np.isfinite(z['current']).all()
    np.testing.assert_array_equal(z['nodes'],NODES)
    return z

def rows(dest,code,f,y,cond,rel,cur,source,controls):
    ref=controls.get(float(f))
    for j,el in enumerate(a.EL):
        for k,pol in enumerate(['VV','HH']):
            v=y[j,k]
            t=dict(rule=code,MHz=f,detuning_kHz=round(1000*(f-10000),5),az_deg=0,el_deg=el,pol=pol,
               source=source,real_m=v.real,imag_m=v.imag,level_dBsm=a.db(v),condition=cond,residual=rel,
               current_norm=cur[j,k])
            if ref is not None:
                r=ref[:,j,k]
                t.update(smooth_dBsm=a.db(r[0]),smooth_range_dB=np.ptp(a.db(r)),
                    phase_span_deg=np.ptp(a.phase(r,r[0])),depth_dB=max(0.,a.db(ref[0,:,k]).max()-a.db(r[0])),
                    error_dB=a.db(v)-a.db(r[0]),phase_deg=a.phase(v,r[0]),error_mm=1000*abs(v-r[0]),
                    miss=abs(a.db(v)-a.db(r[0]))>3,miss_every=(abs(a.db(v)-a.db(r))>3).all())
            dest.append(t)

def plot(df,results):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(4,2,layout='constrained',figsize=(12.5,11),sharex='col')
    for col,(lo,hi) in enumerate([(-500,500),(-12,64)]):
        for code,color in [(246,'#017066'),(346,'#b54419')]:
            d=df[(df.rule==code)&(df.el_deg==60)]
            u=d[d.pol=='VV']
            x=u.detuning_kHz
            axes[0,col].semilogy(x,u.condition,lw=2,color=color,label=f'Q{code}')
            axes[1,col].semilogy(x,u.current_norm,lw=2,color=color)
            for j,p in enumerate(['VV','HH']):
                v=d[d.pol==p]
                axes[2+j,col].plot(v.detuning_kHz,v.level_dBsm,'.-',color=color,lw=1.3,ms=4)
                if code==346:
                    t=results[(results.rule==346)&(results.el_deg==60)&(results.pol==p)]
                    axes[2+j,col].scatter(t.detuning_kHz,t.smooth_dBsm,s=22,c='#202e57',marker='D',label='Smooth combined',zorder=4)
                    h=results[(results.rule==446)&(results.el_deg==60)&(results.pol==p)]
                    axes[2+j,col].scatter(h.detuning_kHz,h.level_dBsm,s=40,c='#7d409a',marker='x',label='Q446 direct',zorder=5)
        for j,z in enumerate(axes[:,col]):
            z.set_xlim(lo,hi)
            z.axvline(28,ls='--',c='#444',alpha=.5)
            z.grid(alpha=.17)
            if col==0:z.set_ylabel(['Condition estimate','VV current norm','VV pair (dBsm)','HH pair (dBsm)'][j])
        axes[0,col].set_title('Order ±6   •   +60°   •   '+('Neighborhood' if col==0 else 'Detail near +28 kHz'))
        axes[-1,col].set_xlabel('Offset from 10 GHz (kHz)')
    axes[0,0].legend();axes[2,0].legend(loc='upper left')
    fig.savefig(HERE/'scan.png',dpi=140)
    plt.close(fig)

def run(draw):
    controls=smooth()
    out=[];audit=[];timing=[]
    for code in [246,346]:
        q=sweep(code)
        j=q['diag'][:,0].argmax()
        timing.append(dict(rule=code,peak_MHz=q['MHz'][j],condition=q['diag'][j,0],n=len(q['MHz']),
             matrix_error=q['matrix_error'].item(),cpu_s=q['cpu_s'].item(),wall_s=q['wall_s'].item(),
             peak_MiB=q['peak_MiB'].item(),max_residual=q['diag'][:,1].max()))
        if code==346:assert q['MHz'][j]==10000.028
        samples=np.r_[10000+NODES,9999.5]
        if code==346:samples=np.r_[samples,10000.028]
        for f in samples:
            z=direct(code,f)
            i=np.flatnonzero(q['MHz']==f).item()
            e=field.whole.relative(q['amp'][i],z['amp'][0])
            h=abs(q['diag'][i,0]/z['diag'][0]-1)
            assert max(e,h)<1.e-6
            audit.append(dict(rule=code,MHz=f,relative_field=e,relative_condition=h,
                cpu_s=z['cpu'].item(),elapsed_s=z['elapsed'].item(),peak_MiB=z['MiB'].item()))
        for i,f in enumerate(q['MHz']):
            rows(out,code,f,q['amp'][i],*q['diag'][i],q['current'][i],'scan',controls)
    d=pd.DataFrame(out)
    tests=d.dropna(subset='smooth_dBsm').to_dict('records')
    for f in [10000,10000.028]:
        v=direct(446,f)
        rows(tests,446,f,v['amp'][0],*v['diag'],v['current'][0],'direct',controls)
    # Also score Q246 at the Q346 peak regardless of the Q246 refinement band.
    az=np.load(HERE/'azimuth.npz')
    assert az['MHz']==10000.028
    np.testing.assert_allclose(az['q346'][0],direct(346,10000.028)['amp'][0],atol=1.e-10)
    peak=controls[10000.028]
    ref=np.tile(peak[0],(72,1,1))
    tags=['Q246','Q346','CFIE']
    series=[dict(pair=az['q246']),dict(pair=az['q346']),dict(pair=ref)]
    v=a.table(tags,series,'pair')
    v['GHz']=10.000028
    v['depth_dB']=a.flat(a.db(ref).max((0,1))-a.db(ref))
    v['depth_bin']=10*(v.depth_dB//10)
    v['smooth_range_dB']=np.tile(np.ptp(a.db(peak),axis=0).ravel(),72)
    for code in [246,346]:v[f'miss_{code}']=abs(v[f'Q{code}_dB'])>3
    v=v.drop(columns=['all_range_dB','last_range_dB','last_max_phase_deg','last_max_rel'])
    x=pd.DataFrame(tests)
    x['depth_bin']=10*(x.depth_dB//10)
    stats=x.groupby(['rule','depth_bin']).agg(n=('pol','size'),over3=('miss','sum'),all_miss=('miss_every','sum')).reset_index()
    for name,part in [('scan.csv',d),('sampled.csv',x),('depth.csv',stats),('audit.csv',pd.DataFrame(audit)),
          ('timing.csv',pd.DataFrame(timing)),('azimuth.csv',v),
          ('az_depth.csv',v.groupby('depth_bin').agg(n=('pol','size'),Q246=('miss_246','sum'),Q346=('miss_346','sum')).reset_index())]:
        a.saved(HERE,name,part,draw)
    if draw:
        plot(d,x)
        a.plot(HERE/'azimuth.png',tags,series,'pair','+28 kHz   ±6')
    print('Verified the frequency scans, 13 direct comparisons and 432 azimuth samples.')
if __name__=='__main__':run('generate' in sys.argv[1:])
