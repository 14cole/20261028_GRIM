"""Build absolute levels, per-angle symmetry errors, changes, gains and losses."""
import sys
from pathlib import Path
import pandas as pd
from cases import *
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OUT=HERE/'plots'
OUT.mkdir(exist_ok=True)
CORE=METHODS[:4]
OLD=ROOT/'PO_REVIEW_6'

def db(x):
    assert np.isfinite(x).all() and (abs(x)>0).all()
    return 10*np.log10(4*np.pi*abs(x)**2)

def load(method,prefix=''):
    with np.load(HERE/f'{prefix}{method}.npz') as z:return {k:z[k] for k in z.files}

def transform(fields,method,i,op,axis,freq,sweeps):
    ref=db(fields[method][f'{i}_base'])
    x=db(fields[method][f'{i}_{op}'])
    u=db(fields['stock'][f'{i}_base'])
    v=db(fields['stock'][f'{i}_{op}'])
    q=db(fields['quartered'][f'{i}_base'])
    r=db(fields['quartered'][f'{i}_{op}'])
    if sweeps:
        a,pol=np.meshgrid(axis,['VV','HH'],indexing='ij')
        f=np.full_like(a,5.)
    else:
        a,f,pol=np.meshgrid(axis,freq,['VV','HH'],indexing='ij')
    depth=ref.max(0)-ref
    after={'mirror':(180-a)%360,'turn':(a+33)%360,'cycle':a}[op]
    df=pd.DataFrame(dict(case=i,group=group(i),method=method,test=op,az_deg=a.ravel(),after_az_deg=after.ravel(),
         el_deg=EL,GHz=f.ravel(),pol=pol.ravel(),ref_dBsm=ref.ravel(),level_dBsm=x.ravel(),
         delta_dB=(x-ref).ravel(),abs_dB=abs(x-ref).ravel(),depth_dB=depth.ravel(),depth_from_dB=10*(depth.ravel()//10),
         field_shift_m=abs(fields[method][f'{i}_{op}']-fields[method][f'{i}_base']).ravel()))
    df['miss']=df.abs_dB>3
    df['above_micro']=df.abs_dB>1e-6
    for key,s,t in [('stock',u,v),('quartered',q,r)]:
        old=abs(t-s).ravel()
        df[key+'_gain']=(old>3)&~df.miss
        df[key+'_loss']=(old<=3)&df.miss
        df[key+'_worse']=df.abs_dB>old+1e-6
        df[key+'_base_move_dB']=(ref-s).ravel()
        df[key+'_base_over3']=df[key+'_base_move_dB'].abs()>3
    return df

def summarize(d,extra=()):
    return d.groupby(['method','test',*extra]).agg(n=('miss','size'),over3=('miss','sum'),above_micro=('above_micro','sum'),
        max_dB=('abs_dB','max'),median_dB=('abs_dB','median'),stock_gain=('stock_gain','sum'),
        stock_loss=('stock_loss','sum'),stock_worse=('stock_worse','sum'),stock_base_over3=('stock_base_over3','sum'),
        quartered_gain=('quartered_gain','sum'),quartered_loss=('quartered_loss','sum'),quartered_worse=('quartered_worse','sum'),
        quartered_base_over3=('quartered_base_over3','sum')).reset_index()

def symmetry(sweeps):
    prefix='sweep_' if sweeps else ''
    pool=CORE if sweeps else METHODS
    data={m:load(m,prefix) for m in pool}
    cases=DEV if sweeps else ALL
    its=['mirror'] if sweeps else ACTIONS[1:]
    axis=data[pool[0]]['az_deg'] if sweeps else AZ
    d=pd.concat([transform(data,m,i,t,axis,F,sweeps) for m in pool for i in cases if i in jobs(m) for t in its],ignore_index=True)
    d.to_csv(HERE/f'{prefix}levels.csv',index=False)
    for file,by in [('totals',()),('groups',['group']),('summary',['case','GHz','pol']),('depth',['depth_from_dB'])]:
        a=summarize(d,by)
        a.to_csv(HERE/f'{prefix}{file}.csv',index=False)
        if file=='totals':print(a.to_string(index=False))
    if sweeps:
        r=[]
        for m in pool:
            for i in cases:
                r.append(dict(method=m,case=i,**{k:data[m][f'{i}_{k}'].item() for k in ('cpu_s','wall_s','peak_MiB')}))
        pd.DataFrame(r).to_csv(HERE/'sweep_timing.csv',index=False)
    else:
        a=summarize(d[d['case'].isin(DEV)])
        a.to_csv(HERE/'development.csv',index=False)
        d[d.miss].to_csv(HERE/'misses.csv',index=False)
        cost=pd.concat([pd.read_csv(HERE/f'{m}_cost.csv') for m in pool])
        frames=[]
        for label,ids in [('all',ALL),('repeat',REPEAT),('development',DEV),('new',FRESH)]:
            v=cost[cost.case.isin(ids)]
            if label=='all':v=v[v.method.isin(CORE)]
            frames.append(v.groupby('method').agg(calls=('cpu_s','size'),cpu_s=('cpu_s','sum'),wall_s=('wall_s','sum'),
                peak_MiB=('peak_MiB','max')).reset_index().assign(group=label))
        pd.concat(frames).to_csv(HERE/'timing.csv',index=False)
    return d

def scale():
    sys.path.insert(0,str(OLD))
    import charting as c
    c.AZ=np.arange(0,360,5.)
    c.EL=np.array([-60.,0.,60.])
    frames=[];times=[]
    for key in ('quad','offset'):
        fields={}
        for m in ('stock','local','combined'):
            d=load(m,'scale_'+key+'_')
            fields[m]=d['amp']
            times.append(dict(shape=key,method=m,**{k:d[k].item() for k in ('triangles','cpu_s','wall_s','peak_MiB')}))
        for j,f in enumerate([3,5]):
            ref=[]
            for n,label in [(4,''),(3,''),(3,'_flip')]:
                with np.load(OLD/f'R5/ref_{key}_{n}_{f}{label}.npz') as z:ref.append(db(z['amp']))
            ref=np.concatenate(ref)
            depth=ref[0].max(0)-ref[0]
            a,e,pol=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
            df=pd.DataFrame(dict(shape=key,GHz=f,az_deg=a.ravel(),el_deg=e.ravel(),pol=pol.ravel(),ref_dBsm=ref[0].ravel(),
                    range_dB=np.ptp(ref,axis=0).ravel(),depth_dB=depth.ravel(),depth_from_dB=10*(depth.ravel()//10)))
            df['screened']=df.range_dB<=.5
            vals={m:c.record(df,ref,m,v[:,:,j]) for m,v in fields.items()}
            frames.append(df)
            c.chart(OUT,'external',key,f,ref,{k.title():v for k,v in vals.items()},3.)
    pd.DataFrame(times).to_csv(HERE/'scale_timing.csv',index=False)
    out=HERE/'reference'
    out.mkdir(exist_ok=True)
    c.report(out,frames,list(fields),'stock')

def compare_plot(data,case,methods,frequency,prefix):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    tests=sorted(set(data.test),reverse=True)
    d=data[(data['case']==case)&(data.GHz==frequency)]
    fig,ax=plt.subplots(4,len(tests),squeeze=False,sharex=True,figsize=(13 if len(tests)>1 else 10,8.6),
                  layout='constrained',gridspec_kw=dict(height_ratios=[1.6,1.,1.6,1.]))
    for j,test in enumerate(tests):
        ax[0,j].set_title({'mirror':'Mirror x','turn':'Turn 33°','cycle':'Cycle vertices'}[test])
        for k,p in enumerate(['VV','HH']):
            hi,lo=ax[2*k:2*k+2,j]
            lo.axhspan(-3,3,color='#e1f0eb')
            lo.axhline(0,color='#2a4759',lw=.7)
            for method,col in zip(methods,['#b7441a','#0b5b77']):
                a=d[(d.method==method)&(d.test==test)&(d.pol==p)].sort_values('az_deg')
                x=a.az_deg
                mark='o' if len(x)<10 else None
                for line,name,style in [(a.ref_dBsm,'base','-'),(a.level_dBsm,'transformed','--')]:
                    hi.plot(x,line,color=col,ls=style,lw=1.45,marker=mark,ms=3.2,label=method.title()+' '+name)
                lo.plot(x,a.delta_dB,color=col,lw=1.35,marker=mark,ms=3.2)
            for y in [hi,lo]:
                y.grid(alpha=.22)
                y.spines[['top','right']].set_visible(False)
                if len(x)<10:y.set_xticks([11,37,79.5,103,161,213])
                else:y.set_xticks(np.arange(0,361,60))
            if j==0:
                hi.set_ylabel(p+' (dBsm)')
                lo.set_ylabel('Change (dB)')
            if k==1:lo.set_xlabel('Original azimuth (degrees)')
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',frameon=False,ncol=4,
               title=f'Case {case}    /    {frequency:g} GHz    /    13° elevation')
    fig.savefig(OUT/f'{prefix}_{case}.png',dpi=126)
    plt.close(fig)

def plots(d,w):
    for i in ALL:
        sub=d[(d['case']==i)&(d.method=='stock')]
        frequency=sub.loc[sub.abs_dB.idxmax(),'GHz']
        compare_plot(d,i,['stock','combined'],frequency,'case')
    for i in DEV:
        compare_plot(w,i,['quartered','combined'],5,'sweep')
        compare_plot(w,i,['stock','local'],5,'local')

if __name__=='__main__':
    if len(sys.argv)==1 or 'scale' in sys.argv:scale()
    if len(sys.argv)==1 or 'grid' in sys.argv:
        d=symmetry(False)
        sweeps=symmetry(True)
        plots(d,sweeps)
