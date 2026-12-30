"""A second resolution screen based only on finer whole-conductor grids."""
from assess import HERE,R8,db,c,report,frame,read,costs,data
import numpy as np
import pandas as pd
import sys
def operands(f,shape='full'):
    if shape=='swept':
        assert f==5
        base=HERE/'R4'
        dst=base/'refined'
        paths=[('D',base/'swept_5_d.npz'),('C',base/'swept_5_c.npz'),
            ('order',dst/'swept_5_fine.npz'),('angle',dst/'swept_5_az.npz')]
        _,values,_=data(shape,f)
    elif f==5:
        dst=HERE/'R1/refined'
        base=HERE/'R1'
        paths=[('D',base/'full_5_d.npz'),('C',base/'full_5_c.npz'),
            ('order',dst/'full_5_fine.npz'),('angle',dst/'full_5_az.npz')]
        _,values,_=data('full',f)
    else:
        dst=HERE/'R5'
        paths=[(k,dst/f'full_10_{t}.npz') for k,t in [('D','d'),('C','c'),('order','q'),('angle','az'),('dense','dense')]]
        values={m:read(R8/f'R2/{m}_3.npz')[:,:,2] for m in ['po','option']}
        for m,k in [('original','high'),('reversed','reverse')]:
            values[m]=read(R8/f'R2/fields_6_10_16_{k}.npz')[-1]
        for n in (2,3):
            for t in ['std','reverse']:
                values[f's{n}_{t}']=read(HERE/f'R2/fields_6_10_16_s{n}_{t}.npz')[-1]
    r={};time=[]
    for name,path in paths:
        with np.load(path) as q:
            r[name]=q['amp']
            assert int(q['GHz'])==f and q['diag'][:,1].max()<1e-7 and q['symmetry'].max()<1e-7
            time.append(dict(method=name,panels=int(q['panels']),unknowns=int(q['unknowns']),
               meridian=int(q['intervals']),azimuth=int(q['M']),peak_MiB=float(q['peak_MiB']),
               cpu_s=float(q['cpu_s']),elapsed_s=float(q['wall_s']),condition=q['diag'][:,0].max(),
               residual=q['diag'][:,1].max(),symmetry=q['symmetry'].max()))
    return dst,r,values,time
def run(f,shape='full'):
    dst,base,v,time=operands(f,shape)
    r=db(np.stack(list(base.values())))
    d=frame(shape,f,r)
    if f==5:
        prev=pd.read_csv(dst.parent/'levels.csv')
        old=prev[prev.GHz==f].reset_index(drop=True)
    else:old=pd.read_csv(R8/'R2/levels.csv')
    d['prior_screen']=old.screened
    d['prior_range_dB']=old.range_dB
    d['joint_screen']=d.screened&d.prior_screen
    vals={}
    for k,x in base.items():
        d[k+'_dBsm']=db(x).ravel()
    for k,x in v.items():
        vals[k]=c.record(d,r,k,x)
        d[k+'_phase_deg']=np.degrees(np.angle(x/base['D'])).ravel()
        d[k+'_diff_m']=abs(x-base['D']).ravel()
    report(dst,[d],list(vals))
    stats=[]
    for name,mask in [('all',np.ones(len(d),bool)),('screened',d.screened),
         ('oblique',d.screened&(d.el_deg!=0)),('excluded',~d.screened),('joint',d.joint_screen)]:
        t=d[mask]
        for m in vals:
            y=abs(t[m+'_dB'])
            for ref in (['reduced','option','po'] if f==5 else ['original','reversed','po']):
                z=abs(t[ref+'_dB'])
                stats.append(dict(subset=name,method=m,baseline=ref,n=len(t),over3=(y>3).sum(),over_half=(y>.5).sum(),
                     median=y.median(),maximum=y.max(),best_over3=(t[m+'_best_dB']>3).sum(),
                     worst_over3=(t[m+'_worst_dB']>3).sum(),gains=((y<=3)&(z>3)).sum(),
                     losses=((y>3)&(z<=3)).sum(),worse=(y>z+1.e-6).sum()))
    pd.DataFrame(stats).to_csv(dst/'comparisons.csv',index=False)
    pd.DataFrame(time).to_csv(dst/'timing.csv',index=False)
    c.chart(dst,'control',shape,f,r,{k:db(base[k]) for k in ('C','order','angle')},.5,ref_name='Whole D')
    if f==10:
        c.chart(dst,'meridian',shape,f,r,{k:db(base[k]) for k in ('C','dense')},.5,ref_name='Whole D')
    groups=({'trial':['po','option','reduced'],'solvers':['reduced','coupled','larger'],
             'adjust':['reduced','corrected','medium']} if f==5 else
            {'tab':['po','option','original'],'normal':['original','s2_std','s3_std'],
             'reverse':['reversed','s2_reverse','s3_reverse'],'pair':['s3_std','s3_reverse']})
    for tag,names in groups.items():
        c.chart(dst,tag,shape,f,r,{k:vals[k] for k in names if k in vals},3.,ref_name='Whole D')
def verify(f,shape='full'):
    dst,base,v,time=operands(f,shape)
    x=pd.read_csv(dst/'levels.csv')
    assert len(x)==432
    ref=db(np.stack(list(base.values())))
    eq=lambda a,b:np.testing.assert_allclose(a,b,atol=1.e-9,rtol=1.e-11)
    eq(x.range_dB,np.ptp(ref,axis=0).ravel())
    eq(x.depth_dB,(ref[0].max(0)-ref[0]).ravel())
    eq(x.ref_dBsm,ref[0].ravel())
    assert np.all(x.screened==(x.range_dB<=.5))
    for m,z in v.items():
        eq(x[m+'_dBsm'],db(z).ravel())
        eq(x[m+'_dB'],(db(z)-ref[0]).ravel())
        eq(x[m+'_best_dB'],np.min(abs(ref-db(z)),axis=0).ravel())
        eq(x[m+'_worst_dB'],np.max(abs(ref-db(z)),axis=0).ravel())
    for q in pd.read_csv(dst/'by_run.csv').itertuples():
        t=x if q.scope=='all' else x[x.screened]
        y=abs(t[q.method+'_dB'])
        assert (q.n,q.over3,q.over_half)==(len(y),(y>3).sum(),(y>.5).sum())
    assert np.array_equal(x.joint_screen,x.screened & x.prior_screen)
    for key,amp in base.items():
        eq(x[key+'_dBsm'],db(amp).ravel())
    groups=dict(all=np.ones(len(x),bool),screened=x.screened,oblique=x.screened & (x.el_deg!=0),
                excluded=~x.screened,joint=x.joint_screen)
    x=pd.read_csv(dst/'levels.csv',float_precision='round_trip')
    for row in pd.read_csv(dst/'comparisons.csv').itertuples():
        cut=x[groups[row.subset]]
        y=cut[row.method+'_dB'].abs()
        z=cut[row.baseline+'_dB'].abs()
        assert (row.n,row.over3,row.over_half,row.gains,row.losses,row.worse)==(
            len(y),(y>3).sum(),(y>.5).sum(),((y<=3)&(z>3)).sum(),((y>3)&(z<=3)).sum(),(y>z+1.e-6).sum())
        assert row.best_over3==(cut[row.method+'_best_dB']>3).sum()
        assert row.worst_over3==(cut[row.method+'_worst_dB']>3).sum()
    print('Checked complete independent refinement and all method levels at',f,'GHz.')
if __name__=='__main__':
    f=int(sys.argv[1])
    if len(sys.argv)<3:run(f)
    verify(f)
