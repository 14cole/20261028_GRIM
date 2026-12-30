"""Offline cross-check of archived complex fields and one-order changes at fixed mesh."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from audit import graded
from solve import HERE,whole
R9=HERE.parents[1]/'PO_REVIEW_9/R5'
AZ=np.arange(0,360,5)
EL=np.array([-60,0,60])
POL=['VV','HH']
I=(slice(None),[0,2],slice(None))
M=96

def db(x):return 10*np.log10(4*np.pi*abs(x)**2)
def phase(x,y):return np.angle(x/y,deg=True)
def rms(x):return 1000*np.sqrt(np.mean(abs(x)**2))

def smooth():
    v=[]
    for p in [12,8]:
        with np.load(R9/f'smooth_10_{p}.npz') as q:
            assert q['converged'] and q['alpha']==.5 and q['GHz']==10 and q['p']==p
            np.testing.assert_array_equal(q['az'],AZ)
            np.testing.assert_array_equal(q['el'],EL)
            v.append(q['amp'])
    v=np.stack(v)
    assert np.ptp(db(v),axis=0).max()<.029
    assert abs(phase(v[0],v[1])).max()<.336
    return v

def grid(n):
    dense=n==32
    old=[R9/('full_10_dense.npz' if dense else 'full_10_c.npz'),
         R9/('axial/bare_32.npz' if dense else 'full_10_q.npz')]
    shell,ix,*_=whole.make(n,M)
    L=shell.shape[1]
    assert L==(527 if dense else 330)
    g=graded(shell[0])
    assert g.sum()==(40 if dense else 44)
    groups=[('base','246',old[0]),('all','358',old[1])]
    for tag,r in [('far','346'),('near','256'),('singular','248')]:
        groups.append((tag,r,HERE/f'shell_{n}_{r}.npz'))
    for tag,r in [('M2','246'),('M3','346'),('polar','146'),('M4','446'),('M5','546')]:
        groups.append((tag,r,HERE/f'mirror_{n}_{r}.npz'))
    fields={};times=[];modes={};cond={}
    for tag,r,path in groups:
        with np.load(path) as q:
            assert q['M']==M and q['n']==n and q['GHz']==10 and q['drive_order']==4
            np.testing.assert_array_equal(q['az'],AZ)
            np.testing.assert_array_equal(q['el'],EL)
            np.testing.assert_array_equal(q['rule'],list(map(int,r)))
            assert q['intervals' if 'intervals' in q else 'meridian']==L
            assert q['diag'][:,1].max()<1.e-8 and q['symmetry'].max()<1.e-8
            with_fins='intervals' in q
            y=q['bare']
            assert y.shape==(72,3,2)
            np.testing.assert_array_equal(y,np.tile(y[:18],(4,1,1)))
            # Fifteen degrees is four cells and three increments of the input angles.
            repeat=abs(y[3:]-y[:-3]).max()
            span=np.ptp(db(y),axis=0).max()
            assert repeat<1.e-10 and span<1.e-8
            if not with_fins:np.testing.assert_array_equal(y,q['amp'])
            if path.parent==HERE:
                np.testing.assert_allclose(q['shell'],shell[0],rtol=0,atol=1.e-13)
                np.testing.assert_array_equal(q['first'],ix[0])
            fields[tag]=y
            cond[tag]=q['diag'][:M,0]
            if 'modal' in q:
                modes[tag]=q['modal']
                assert q['modal'].shape==(96,18,3,2)
                np.testing.assert_allclose(q['modal'].sum(axis=0),y[:18],rtol=1e-10,atol=1.e-13)
            times.append(dict(n=n,meridian=L,method=tag,rule=('mixed' if r=='146' else r),graded=g.sum(),
                        panels=L*M,unknowns=(2*L-1)*M,includes_fins=with_fins,
                        cpu_s=float(q['cpu_s']),elapsed_s=float(q['wall_s']),matrix_cpu_s=float(q['stages'][0,0]),
                        peak_MiB=float(q['peak_MiB']),residual=q['diag'][:M,1].max(),
                        repeat_m=repeat,azimuth_span_dB=span,cond=cond[tag].max(),reciprocity=q['symmetry'][:M].max()))
    checks=[]
    for mirror,original in [('M2','base'),('M3','far')]:
        x,y=fields[mirror],fields[original]
        delta=abs(db(x)-db(y)).max()
        rel=np.linalg.norm(x-y)/np.linalg.norm(y)
        assert rel<1.e-8 and delta<1.e-6
        checks.append(dict(meridian=L,method=mirror,max_dB=delta,max_deg=abs(phase(x,y)).max(),
                           relative=rel,maximum_mm=1000*abs(x-y).max()))
    return L,fields,modes,cond,times,checks

def values(L,f,g):
    az,el,pol=np.meshgrid(AZ,EL,POL,indexing='ij')
    ref=db(g[0])
    t=pd.DataFrame(dict(meridian=L,GHz=10,az_deg=az.ravel(),el_deg=el.ravel(),pol=pol.ravel(),
                        ref_dBsm=ref.ravel(),range_dB=np.ptp(db(g),axis=0).ravel(),
                        range_deg=abs(phase(g[0],g[1])).ravel(),depth_dB=(ref.max(axis=0)-ref).ravel(),
                        overall_depth_dB=(ref.max(axis=(0,1))-ref).ravel()))
    for name,y in f.items():
        t[name+'_dBsm']=db(y).ravel()
        t[name+'_dB']=(db(y)-ref).ravel()
        t[name+'_deg']=phase(y,g[0]).ravel()
        t[name+'_mm']=1000*abs(y-g[0]).ravel()
    return t

def score(L,f,t):
    totals=[]
    depth=[]
    cuts=[]
    groups=dict(list(t.groupby(['el_deg','pol'])))
    for k in f:
        v=t[k+'_dB'].abs()
        old=t.base_dB.abs()
        for scope,take in [('all',np.ones(len(t),bool)),('oblique',t.el_deg!=0),('broadside',t.el_deg==0)]:
            x,y=old[take],v[take]
            totals.append(dict(meridian=L,method=k,scope=scope,n=len(x),over3=(y>3).sum(),over_half=(y>.5).sum(),
                           gained=((x>3)&(y<=3)).sum(),lost=((x<=3)&(y>3)).sum(),worse=(y>x+1.e-6).sum(),
                           maximum_dB=y.max(),max_phase_deg=t.loc[take,k+'_deg'].abs().max(),
                           complex_rms_mm=np.sqrt(np.mean(t.loc[take,k+'_mm']**2))))
        for d,x in t.groupby(10*(t.overall_depth_dB//10)):
            w=v.loc[x.index]
            depth.append(dict(meridian=L,method=k,depth_from_dB=d,n=len(w),over3=(w>3).sum(),over_half=(w>.5).sum()))
        for (el,p),x in groups.items():
            w=v.loc[x.index]
            cuts.append(dict(meridian=L,method=k,el_deg=el,pol=p,n=len(w),over3=(w>3).sum(),
                             over_half=(w>.5).sum(),maximum_dB=w.max(),max_phase_deg=x[k+'_deg'].abs().max()))
    return totals,depth,cuts

def shifts(L,f):
    changes=[]
    pairs=[('base',tag) for tag in ['all','far','near','singular','polar','M4','M5']]
    pairs+=[('far','all'),('far','M4'),('M4','M5')]
    a=rms((f['all']-f['base'])[I])
    for start,end in pairs:
        x,y=f[start][I],f[end][I]
        v=abs(db(y)-db(x))
        changes.append(dict(meridian=L,start=start,end=end,n=v.size,over3=(v>3).sum(),over_half=(v>.5).sum(),
                maximum_dB=v.max(),max_phase_deg=abs(phase(y,x)).max(),rms_mm=rms(y-x),
                fraction_of_full=rms(y-x)/a,residual_to_all=rms(y-f['all'][I])/a))
    return changes

def modal(L,modes,cond):
    out=[]
    for lo,hi in [('M2','M3'),('M3','M4'),('M4','M5'),('M2','polar')]:
        z=(modes[hi]-modes[lo])[:,:,[0,2],:]
        pairs=[]
        for m in range(M//2+1):
            ids=sorted({m,(-m)%M})
            v=z[ids].sum(axis=0)
            pairs.append(v)
            out.append(dict(meridian=L,start=lo,end=hi,index=m,rms_mm=rms(v),
                      other_modes_mm=rms(z.sum(axis=0)-v),fraction_remaining=rms(z.sum(axis=0)-v)/rms(z.sum(axis=0)),
                      start_cond=max(cond[lo][ids]),end_cond=max(cond[hi][ids]),
                      **{str(el)+'_'+p+'_rms_mm':rms(v[:,i,j]) for i,el in enumerate([-60,60]) for j,p in enumerate(POL)}))
        np.testing.assert_allclose(np.sum(pairs,axis=0),z.sum(axis=0),atol=1.e-12)
    return out

def run(draw=False):
    audit=pd.read_csv(HERE/'audit.csv')
    assert len(audit)==10 and audit.relative.max()<1.e-11
    assert set(zip(audit.n,audit.trial))=={(n,t) for n in (20,32) for t in range(1,6)}
    g=smooth()
    records={key:[] for key in ('timing','mirror','summary','depth','cuts','shifts','modes')}
    all_levels=[]
    for n in (20,32):
        L,f,modes,c,times,checks=grid(n)
        t=values(L,f,g)
        all_levels.append(t)
        for key,r in zip(('summary','depth','cuts'),score(L,f,t)):records[key].extend(r)
        for key,r in [('timing',times),('mirror',checks),('shifts',shifts(L,f)),('modes',modal(L,modes,c))]:
            records[key].extend(r)
        if draw:
            from plots import lines
            lines(HERE,L,t)
            lines(HERE,L,t,split=True)
    for key in ['levels',*records]:
        df=pd.concat(all_levels,ignore_index=True) if key=='levels' else pd.DataFrame(records[key])
        target=HERE/(key+'.csv')
        if draw:df.to_csv(target,index=False)
        pd.testing.assert_frame_equal(df,pd.read_csv(target),check_dtype=False,rtol=1.e-9,atol=1.e-10)
    if draw:
        from plots import shifts_plot
        shifts_plot(HERE,pd.DataFrame(records['modes']),pd.DataFrame(records['shifts']))
    print('Verified fixed surfaces, independent assembly checks, signed differences, phase, order changes and harmonic sums.')

if __name__=='__main__':run('generate' in sys.argv[1:])
