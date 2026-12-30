"""Compute R3 signed deltas, aggregate errors and plot per-look levels and errors."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_2/R8'
def db(a):
    assert np.isfinite(a).all() and (abs(a)>0).all()
    return 10*np.log10(4*np.pi*abs(a)**2)
def read(name):
    with np.load(HERE/(name+'.npz')) as a:
        return dict(a)
def frame(case,az,el,f,n,ref,spread):
    a,e,g,p=np.meshgrid(az,el,f,['VV','HH'],indexing='ij')
    return pd.DataFrame(dict(case=case,triangles=n,GHz=g.ravel(),az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel(),
        ref_dBsm=ref.ravel(),range_dB=spread.ravel(),screened=spread.ravel()<=.5,
        depth_dB=(ref.max(axis=0)-ref).ravel()))
def add(t,method,x):
    t[method+'_dBsm']=x.ravel()
    t[method+'_dB']=x.ravel()-t.ref_dBsm
def plot(label,d,lines,log=False):
    freqs=sorted(d.GHz.unique())
    el=sorted(d.el_deg.unique())
    fig,axs=plt.subplots(4,len(freqs)*len(el),figsize=(4.3*len(freqs)*len(el),9.2),layout='constrained',sharex=True)
    for i,(f,e) in enumerate([(f,e) for f in freqs for e in el]):
        for j,p in enumerate(['VV','HH']):
            a,b=axs[2*j:2*j+2,i]
            r=d[(d.pol==p)&(d.el_deg==e)&(d.GHz==f)].sort_values('az_deg')
            if not j:a.set_title(f'{f:g} GHz   /   {e:g}° elevation')
            if not i:
                a.set_ylabel(f'{p}    dBsm')
                b.set_ylabel('Signed difference    dB')
            a.plot(r.az_deg,r.ref_dBsm,color='#152e4d',lw=2.6,label='Reference')
            b.axhline(0,color='#152e4d',lw=.9)
            if log:b.set_yscale('symlog',linthresh=1.e-9)
            for (key,leg),color,style in zip(lines.items(),['#c65c23','#148071','#9454ae'],['--','-',':']):
                a.plot(r.az_deg,r[key+'_dBsm'],color=color,label=leg,ls=style,lw=1.5)
                b.plot(r.az_deg,r[key+'_dB'],color=color,ls=style,lw=1.5)
            rejected=r[~r.screened]
            if len(rejected):a.scatter(rejected.az_deg,rejected.ref_dBsm,color='black',marker='x',s=15,lw=.9)
            if j:b.set_xlabel('Azimuth    degrees')
            for ax in a,b:
                ax.grid(alpha=.18)
                ax.spines[['top','right']].set_visible(False)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/(label+'.png'),dpi=110)
    plt.close(fig)
def report(frames,filename,methods,keys):
    d=pd.concat(frames,ignore_index=True)
    d['depth_from_dB']=10*(d.depth_dB//10)
    d.to_csv(HERE/(filename+'.csv'),index=False)
    y=[]
    for k in methods:
        z=d[keys+['pol','depth_from_dB','screened']].copy()
        z['method']=k
        z['err']=abs(d[k+'_dB'])
        z['over3']=z.err>3
        z['shift']=z.err>1e-6
        z['gain']=(abs(d[methods[0]+'_dB'])>3)&~z.over3
        z['loss']=(abs(d[methods[0]+'_dB'])<=3)&z.over3
        y.append(z)
    allrows=pd.concat(y,ignore_index=True)
    for suffix,extra in [('summary',[]),('depth',['pol','depth_from_dB'])]:
        z=allrows.groupby(keys+['method','screened']+extra).agg(n=('err','size'),max_dB=('err','max'),median_dB=('err','median'),
            over3=('over3','sum'),over_1e6th=('shift','sum'),gain=('gain','sum'),loss=('loss','sum')).reset_index()
        z.to_csv(HERE/(filename+'_'+suffix+'.csv'),index=False)
def corners():
    frames=[]
    az,el,f=np.arange(20.,71.,2.5),[0.,15.],[3.,5.]
    keys=['az_deg','el_deg','f_GHz','pol']
    samples=pd.MultiIndex.from_product([az,el,f,['VV','HH']],names=keys)
    t=pd.read_csv(OLD/'wave.csv')
    ref=np.stack([t[(t.triangles==n)&(t.method==eq)].set_index(keys).reindex(samples).level_dBsm.to_numpy()
                  for n in (2444,1520) for eq in ('EFIE','CFIE')]).reshape(4,len(az),2,2,2)
    for case in ['repeat','wide','low']:
        double=db(read(f'control_{case}')['double'])
        for n in ([44,824] if case=='repeat' else [44]):
            for flip in [0,1]:
                tests={rev:read(f'{rev}_{case}_{n}_{flip}') for rev in ['old','bevel','native']}
                for what in (['double','amp'] if case=='repeat' else ['double']):
                    target,span=(double[1],np.ptp(double,axis=0)) if what=='double' else (ref[0],np.ptp(ref,axis=0))
                    d=frame(case,az,el,f,n,target,span)
                    d['component']='double' if what=='double' else 'total'
                    d['flip']=flip
                    for k,v in tests.items():add(d,k,db(v[what]))
                    frames.append(d)
                    if not flip and n==44:
                        plot(f'{case}_{what}',d,{'old':'Before','native':'Submitted'})
    report(frames,'corners',['old','bevel','native'],['case','component','triangles','flip'])
def rocket():
    frames=[]
    for case in ['bare','dielectric']:
        data={rev:read(f'{rev}_{case}') for rev in ['bevel','split','native','fallback']}
        for rev,q in data.items():
            base=db(q['alone'])
            d=frame(case,q['az'],q['el'],q['GHz'],int(q['triangles']),base,np.zeros_like(base))
            d['revision']=rev
            for k in ('amp','reverse'):add(d,k,db(q[k]))
            d['complex_delta_m']=abs(q['amp']-q['alone']).ravel()
            if rev=='native':
                add(d,'bevel',db(data['bevel']['amp']))
                assert abs(db(data['bevel']['alone'])-base).max()<1.e-7
                for f in ([1.19,3.77],[6.58,10.]):
                    plot(f'{case}_{f[0]:g}',d[d.GHz.isin(f)],{'bevel':'Before frequency split','amp':'Submitted'})
                d=d.drop(columns=['bevel_dBsm','bevel_dB'])
            frames.append(d)
    report(frames,'rocket',['amp','reverse'],['case','revision'])
    frames=[]
    for case in ['bare','dielectric']:
        data={rev:read(f'{rev}_{case}') for rev in ['split','native','fallback']}
        q=data['split']
        base=db(q['amp'])
        d=frame(case,q['az'],q['el'],q['GHz'],int(q['triangles']),base,np.zeros_like(base))
        for k in ('native','fallback'):
            add(d,k,db(data[k]['amp']))
            d[k+'_abs_m']=abs(q['amp']-data[k]['amp']).ravel()
        frames.append(d)
        for f in ([1.19,3.77],[6.58,10.]):
            plot(f'phase_{case}_{f[0]:g}',d[d.GHz.isin(f)],{'native':'C','fallback':'Fallback'})
    report(frames,'phase_rocket',['native','fallback'],['case'])
def timing():
    rows=[]
    for path in sorted(HERE.glob('*.npz')):
        z=read(path.stem)
        if 'cpu_s' not in z:continue
        rev,case=path.stem.split('_',1)
        rows.append(dict(revision=rev,case=case,**{k:float(z[k]) for k in ['cpu_s','wall_s','peak_MiB',
                    'triangles','max_normal_deg','tilted_triangles'] if k in z}))
    pd.DataFrame(rows).to_csv(HERE/'timing.csv',index=False)
if __name__=='__main__':
    corners()
    rocket()
    timing()
