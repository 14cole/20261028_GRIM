"""Report paired differences in each method's own reference frame."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
H=Path(__file__).resolve().parent
PREV=H.parents[1]/'PO_REVIEW_6'
U=np.unique(np.r_[np.arange(0.,360.,30.),11.,37.,79.5,103.,161.,213.])
D=np.unique(np.r_[np.arange(0.,360.,30.),0.,30.,45.,60.,89.,90.,144.,222.,265.,270.,310.])
F=np.array([2.,5.,10.])
def db(z):
    assert np.isfinite(z).all() and np.min(abs(z))>0.
    return 10*np.log10(4*np.pi*abs(z)**2)
def load(name):
    with np.load(H/(name+'.npz')) as f:return {k:f[k] for k in f}
def read(name):return pd.read_csv(H/(name+'.csv'),dtype={'case':str},float_precision='round_trip')
def pair(kind,sample,key,n1,n2,az,el,fs,before,after,terms=None):
    a,f,p=np.meshgrid(az,fs,['VV','HH'],indexing='ij')
    target={'turn':(a+33)%360.,'mirror':(180.-a)%360.}.get(kind,a)
    frame=pd.DataFrame(dict(test=kind,sample=sample,case=key,ref_triangles=n1,test_triangles=n2,
                     az_deg=a.ravel(),other_az_deg=target.ravel(),el_deg=el,GHz=f.ravel(),pol=p.ravel()))
    for tag,(base,test) in zip(('stock','trial'),(before,after)):
        u,v=db(base),db(test)
        assert u.shape==a.shape==v.shape
        frame[tag+'_ref_dBsm']=u.ravel()
        frame[tag+'_dBsm']=v.ravel()
        frame[tag+'_depth_dB']=(u.max(0)-u).ravel()
        frame[tag+'_dB']=(v-u).ravel()
        frame[tag+'_shift_m']=abs(test-base).ravel()
    if terms is not None:
        for label,val in zip(('surface','edge','later'),terms):
            frame[label+'_shift_m']=abs(val).ravel()
    e=abs(frame.stock_dB)
    b=abs(frame.trial_dB)
    frame['gain']=(e>3.)&(b<=3.)
    frame['loss']=(e<=3.)&(b>3.)
    frame['worse']=b>e+1.e-6
    frame['ref_change_dB']=frame.trial_ref_dBsm-frame.stock_ref_dBsm
    return frame

def motions():
    data=load('stock_motion')
    points=read('stock_cost')
    for name in ['pose','planar']:
        trial=load(name+'_motion')
        for k,v in trial.items():
            key,tag=k.split('_')
            if tag=='base':continue
            base=key+'_base'
            n=int(points[points.case==key].triangles.iloc[0])
            diag=tag=='flip'
            sample='development' if key in ('d-1','39','1089','1167') else 'held'
            yield pair(tag,sample,key,n,n,D if diag else U,60. if diag else 13.,[10.] if diag else F,
                       (data[base][0],data[k][0]),(trial[base][0],v[0]),data[k][1:]-data[base][1:])

def corners():
    a,b,c=[load('corners_'+tag) for tag in ['stock','trial','parent']]
    old=read('corners_stock')
    for key in a:
        n=int(old[old.case==key].triangles.iloc[0])
        dev=key in ['39','787','851']
        nparent=n-2 if dev else n-2*int((old[old.case==key].tip.max()+1))
        yield pair('tip','development' if dev else 'held',key,nparent,n,U,13.,[5.,10.],
                   (c[key],a[key]),(c[key],b[key]))

def coatings():
    a,b=[load('metal_'+tag) for tag in ['stock','trial']]
    for key in ['box','flat','panel','round']:
        n=int(a[key+'_n'])
        sample='development' if key=='box' else 'held'
        yield pair('metal',sample,key,n,n,a['az'],float(a[key+'_el']),a[key+'_freq'][1:],
                   (a[key+'_full'][:,1:],a[key+'_mixed'][:,1:]),(b[key+'_full'][:,1:],b[key+'_mixed'][:,1:]))

def report(full):
    full.to_csv(H/'levels.csv',index=False)
    stats=[]
    for method in ['stock','trial']:
        z=full[['test','case','sample','GHz','pol','gain','loss','worse','ref_change_dB']].copy()
        z['method']=method
        z['abs_dB']=abs(full[method+'_dB'])
        z['miss']=z.abs_dB>3.
        z['shift']=z.abs_dB>1.e-6
        z['depth_from_dB']=10*(full[method+'_depth_dB']//10)
        z['ref_moved']=abs(z.ref_change_dB)>3
        stats.append(z)
    a=pd.concat(stats,ignore_index=True)
    for name,extra in [('totals',[]),('samples',['sample']),('summary',['case','GHz','pol']),('depth',['depth_from_dB','pol'])]:
        d=a.groupby(['test','method']+extra).agg(n=('miss','size'),over3=('miss','sum'),above_micro=('shift','sum'),
          max_abs_dB=('abs_dB','max'),gained=('gain','sum'),lost=('loss','sum'),worse=('worse','sum'),
          ref_moved=('ref_moved','sum')).reset_index()
        d.to_csv(H/(name+'.csv'),index=False)
        if not extra:print(d.to_string(index=False))
    full[(abs(full.stock_dB)>3)|(abs(full.trial_dB)>3)].to_csv(H/'misses.csv',index=False)
def physical(plots):
    sys.path.insert(0,str(PREV))
    import charting as c
    c.AZ=np.arange(0.,360.,5.)
    c.EL=np.array([-60.,0.,60.])
    out=H/'physical'
    out.mkdir(exist_ok=True)
    frames=[];cost=[]
    methods=['stock','pose','planar']
    for key in ['quad','offset']:
        fields={m:load('physical_'+m) for m in methods}
        for method,v in fields.items():cost.append([key,method,*v[key+'_cost']])
        for i,f in enumerate([3,5]):
            r=[]
            for n,tag in [(4,''),(3,''),(3,'_flip')]:
                with np.load(PREV/f'R5/ref_{key}_{n}_{f}{tag}.npz') as z:r.extend(db(z['amp']))
            r=np.stack(r)
            depth=r[0].max(0)-r[0]
            a,e,p=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
            df=pd.DataFrame(dict(shape=key,GHz=f,az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel(),
                ref_dBsm=r[0].ravel(),range_dB=np.ptp(r,axis=0).ravel(),depth_dB=depth.ravel(),
                depth_from_dB=10*(depth.ravel()//10)))
            df['screened']=df.range_dB<=.5
            vals={m:c.record(df,r,m,v[key][:,:,i]) for m,v in fields.items()}
            if plots:c.chart(out,'physical',key,f,r,vals,3.)
            frames.append(df)
    pd.DataFrame(cost,columns=['body','method','triangles','cpu_s','wall_s','peak_MiB']).to_csv(out/'cost.csv',index=False)
    c.report(out,frames,methods,'stock')
def cross_rows():
    x,y,z=[load('cross_'+m) for m in ['stock','pose','planar']]
    costs=read('stock_cost')
    for k,v in x.items():
        i,action=k.split('_')
        if action=='base':continue
        base=i+'_base'
        n=int(costs[costs.case==i].triangles.iloc[0])
        q=pair(action,'development' if i=='d-1' else 'held',i,n,n,D,60.,[10.],
               (x[base],v),(y[base],y[k]))
        q=q.rename(columns={c:c.replace('trial_','pose_') for c in q if c.startswith('trial_')})
        q=q.drop(columns=['gain','loss','worse','ref_change_dB'])
        ref,test=db(z[base]),db(z[k])
        q['planar_ref_dBsm']=ref.ravel()
        q['planar_dBsm']=test.ravel()
        q['planar_dB']=(test-ref).ravel()
        q['planar_depth_dB']=(ref.max(0)-ref).ravel()
        q['planar_shift_m']=abs(z[k]-z[base]).ravel()
        yield q
def cross_scores(plots):
    x=pd.concat(list(cross_rows()),ignore_index=True)
    x.to_csv(H/'cross.csv',index=False)
    a=[]
    for key in ['stock','pose','planar']:
        d=x[['test','case','pol','sample']].copy()
        d['method']=key
        d['abs_dB']=abs(x[key+'_dB'])
        d['miss']=d.abs_dB>3
        d['gain']=~d.miss&(abs(x.stock_dB)>3)
        d['loss']=d.miss&(abs(x.stock_dB)<=3)
        d['depth_from_dB']=10*(x[key+'_depth_dB']//10)
        a.append(d)
    for name,keys in [('totals',[]),('depth',['depth_from_dB','pol'])]:
        t=pd.concat(a).groupby(['method','test']+keys).agg(n=('miss','size'),over3=('miss','sum'),
                  gained=('gain','sum'),lost=('loss','sum'),max_abs_dB=('abs_dB','max')).reset_index()
        t.to_csv(H/f'cross_{name}.csv',index=False)
        if not keys:print(t.to_string(index=False))
    if plots:
        from plots import cross_plots
        cross_plots(x)
if __name__=='__main__':
    if '--cross' in sys.argv:
        cross_scores('--tables' not in sys.argv)
        sys.exit()
    make='--tables' not in sys.argv
    df=pd.concat([*motions(),*corners(),*coatings()],ignore_index=True)
    report(df)
    physical(make)
    if make:
        from plots import all_plots
        all_plots(df)
