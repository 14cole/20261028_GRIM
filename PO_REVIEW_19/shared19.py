"""Matched levels and sensitivity to reference choice. No fitting in this module."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

BASE=Path(__file__).resolve().parent
SRC=BASE.parent
PREV=SRC/'PO_REVIEW_18'
sys.path.append(str(SRC/'PO_REVIEW_16/R1'))
from draw import frame,axes,finish
KEY=['az_deg','el_deg','pol']
FEATURES=['T12','G12']
FIT=['plain','W1','strong']
COLORS=['#b3562a','#00766e','#55489f']
def extend(v):
    assert v.size==108
    return np.tile(v.reshape(18,3,2),(4,1,1))
def full(v):
    v=np.asarray(v)
    if v.size==108:v=extend(v)
    if v.shape==(432,):v=v.reshape(72,3,2)
    assert v.shape==(72,3,2)
    np.testing.assert_allclose(v,np.tile(v[:18],(4,1,1)),rtol=1.e-10,atol=1.e-13)
    return v.reshape(-1)
def level(v):
    assert np.iscomplexobj(v)
    return 10*np.log10(4*np.pi*np.abs(v)**2)
def depth(v):
    y=v.reshape(72,3,2)
    return (y.max(0)-y).ravel()
def new(tag,case,freq):
    return pd.DataFrame(dict(az_deg=np.repeat(np.arange(0,360,5),6),
        el_deg=np.tile(np.repeat([-60,0,60],2),72),pol=np.tile(['VV','HH'],216),
        region=np.tile(['oblique']*2+['broadside']*2+['oblique']*2,72),
        GHz=freq,case=case,tag=tag))
def store(folder,name,v,make):
    assert len(v)>0 and np.isfinite(v.select_dtypes('number')).all().all(),name
    dest=folder/name
    if make:v.to_csv(dest,index=False,compression=dict(method='gzip',mtime=1) if name.endswith('gz') else None)
    pd.testing.assert_frame_equal(pd.read_csv(dest),v.reset_index(drop=True),check_dtype=False,
                                  rtol=1.e-8,atol=1.e-9,check_exact=False)
def scaled(x,y):return np.linalg.norm(x-y)/np.linalg.norm(y)
def rms(x):return np.sqrt(np.mean(np.square(x)))
def compare(tag,case,freq,basis,method,value,prefit,w1,refs):
    q=new(tag,case,freq)
    q['method']=basis;q['variant']=method
    x,y,u=(full(t) for t in [value,prefit,w1])
    q['real_m']=x.real;q['imag_m']=x.imag;q['level_dBsm']=level(x)
    q['plain_dBsm']=level(y);q['W1_dBsm']=level(u)
    q['shift_dB']=q.level_dBsm-q.plain_dBsm
    q['vs_W1_dB']=q.level_dBsm-q.W1_dBsm
    fields={}
    for name,a in refs.items():
        r=full(a)
        q[name+'_dBsm']=level(r)
        q[name+'_depth_dB']=depth(level(r))
        q[name+'_delta_dB']=q.level_dBsm-level(r)
        fields[name]=np.abs(q[name+'_delta_dB'])>3
        q[name+'_miss']=fields[name]
    for name,prefix in [('ref',''),('fit','fit_')]:
        err=q[name+'_delta_dB']
        q[prefix+'abs_dB']=err.abs()
        for p,c in [('',y),('vs_W1_',u)]:
            old=level(c)-q[name+'_dBsm']
            q[prefix+p+'gain']=(old.abs()>3)&(err.abs()<=3)
            q[prefix+p+'loss']=(old.abs()<=3)&(err.abs()>3)
            q[prefix+p+'farther']=err.abs()>old.abs()
    delta=np.stack([q[k+'_delta_dB'] for k in refs])
    q['range_dB']=np.ptp(delta,axis=0)
    q['max_abs_dB']=np.abs(delta).max(0)
    q['all_pass']=q.max_abs_dB<=3
    q['all_miss']=np.abs(delta).min(0)>3
    q['split']=~(q.all_pass|q.all_miss)
    q['close']=q.range_dB<=.5
    r=full(refs['ref'])
    q['real_ref_m']=r.real;q['imag_ref_m']=r.imag
    q['relative']=np.abs(x/r-1)
    q['phase_deg']=np.angle(x/r,deg=True)
    q['delta_dB']=q.ref_delta_dB
    q['depth_dB']=q.ref_depth_dB
    q['bin_dB']=10*(q.depth_dB//10).astype(int)
    q['over_half']=q.abs_dB>.5
    q['span_ok']=abs(q.ref_dBsm-q.coarse_dBsm)<=.5
    return q

def scores(d,by,extra=None):
    agg=dict(n=('pol','size'),median_abs=('abs_dB','median'),peak_abs=('abs_dB','max'),
             median_fit=('fit_abs_dB','median'),peak_fit=('fit_abs_dB','max'),
             worst_all=('max_abs_dB','max'),max_spread=('range_dB','max'),
             median_relative=('relative','median'))
    for k in d.select_dtypes('bool').columns:agg[k]=(k,'sum')
    if extra:agg.update(extra)
    return d.groupby(['tag','case','GHz','method','variant']+by,sort=False).agg(**agg).reset_index()

def results(d,extra=None):
    out={'levels.csv.gz':d}
    for name,keys in [('summary',[]),('cuts',['el_deg','pol']),('region',['region']),('depth',['bin_dB'])]:
        out[name+'.csv']=scores(d,keys,extra)
    out['stable.csv']=scores(d[d.close],[],extra)
    out['two_mesh.csv']=scores(d[d.span_ok],[],extra)
    return out

def curves(folder,d):
    for (tag,method),x in d.groupby(['tag','method'],sort=False):
        fig,ax=frame(f"{x.case.iloc[0]}   ·   {x.GHz.iloc[0]:g} GHz   ·   {method}   ·   coupled minus fine ordinary reference")
        for i,el in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                a,b=axes(ax,i,j,el,pol,'Level (dBsm)','Difference (dB)')
                sub=x[(x.el_deg==el)&(x.pol==pol)]
                q=sub[sub.variant=='plain']
                assert len(q)==72
                a.plot(q.az_deg,q.ref_dBsm,color='#13293b',lw=1.9,label='Fine ordinary')
                a.fill_between(q.az_deg,q.fit_dBsm,
                               q.ref_dBsm,color='#93b4c3',alpha=.55,label='To fitted')
                b.axhspan(-3,3,color='#e3f3ed')
                b.axhline(0,color='#5b7785',lw=.65)
                for k,key in enumerate(FIT):
                    t=sub[sub.variant==key]
                    assert len(t)==72
                    for h,y in [(a,t.level_dBsm),(b,t.delta_dB)]:
                        h.plot(t.az_deg,y,label=['Plain','Weight 1','Weight 10'][k],
                               lw=1.2,ls=['--','-','-.'][k],color=COLORS[k])
        finish(fig,ax,folder/(tag+'_'+method+'.png'))

def numbers(folder,d,times=None):
    """One compact, identical listing for a new or rescored drawing."""
    lines=['# Per-look comparisons by drawing','',
        '[Signed levels](levels.csv.gz) · [Totals](summary.csv) · [Each cut](cuts.csv) · [Depth counts](depth.csv) · [Regional totals](region.csv)','',
        'Each row includes 432 samples, with quarter turns counted. Absolute error uses the finer ordinary reference. A gain moves from over 3 dB to within 3 dB compared with the plain trial on the same basis. A loss goes the other way. The fine fitted reference is a separate check. A split means that the reference choice changes the verdict. Depth uses the fine ordinary peak on each elevation and polarization cut.','']
    def table(header,rows):
        lines.append('|'+'|'.join(header)+'|')
        lines.append('|---|'+'---:|'*(len(header)-1))
        for row in rows:
            assert len(row)==len(header)
            lines.append('|'+'|'.join(map(str,row))+'|')
        lines.append('')
    for tag,g in d.groupby('tag',sort=False):
        lines+=['## '+g.case.iloc[0]+' at '+str(int(g.GHz.iloc[0]))+' GHz','',
            ' · '.join(f'[{k} by azimuth]({tag}_{k}.png)' for k in FEATURES),'']
        rows=[];worst=[]
        for (k,v),x in g.groupby(['method','variant'],sort=False):
            assert len(x)==432
            w=x.loc[x.abs_dB.idxmax()]
            rows.append([k+' '+v,x.ref_miss.sum(),f'{x.gain.sum()} / {x.loss.sum()}',x.fit_miss.sum(),
                f'{x.fit_gain.sum()} / {x.fit_loss.sum()}',x.all_pass.sum(),x.all_miss.sum(),x.split.sum(),
                f'{x.abs_dB.median():.3f}',f'{x.abs_dB.max():.3f}'])
            worst.append([k+' '+v,f'{w.az_deg}° / {w.el_deg}° {w.pol}',f'{w.level_dBsm:.3f}',f'{w.ref_dBsm:.3f}',
                    f'{w.delta_dB:+.3f}',f'{w.depth_dB:.3f}',f'{w.fit_dBsm:.3f}',f'{w.fit_delta_dB:+.3f}',f'{w.range_dB:.3f}'])
        table(['Space and fit','Miss','Gain / loss','Fitted miss','Fitted gain / loss','Pass all','Miss all','Split','Median, dB','Max, dB'],rows)
        lines+=['The largest discrepancy against the fine ordinary control for each setting appears below. Levels are in dBsm. Errors, depths and the range across all controls are in dB.','']
        table(['Space and fit','Az / el','Trial','Fine','Error','Depth','Fitted','Error','Range'],worst)
        rows=[]
        for (pol,h),x in g.groupby(['pol','bin_dB']):
            rows.append([f'{pol} {h}–{h+10} dB',len(x)//6]+[x[(x.method==k)&(x.variant==v)].ref_miss.sum()
                       for k in FEATURES for v in FIT])
        table(['Depth','Samples']+[k+' '+v for k in FEATURES for v in FIT],rows)
        if times is None:continue
        rows=[]
        for (k,v),x in g.groupby(['method','variant'],sort=False):
            rows.append([k+' '+v,f'{rms(x.body):.5f}',f'{rms(x.fin):.5f}',f'{rms(x.tipward):.5f}',
                           x.both_inside.sum(),x.closer_with_interior.sum(),
                           f'{x.both_gain.sum()} / {x.both_loss.sum()}',f'{x.root_relative.median():.4f}',
                           f'{x.scaled_surface.median():.4%}'])
        lines+=['RMS values are relative to unit incident amplitude. Inside counts trials with both held groups improved. Closer also requires a smaller absolute level error. Joint gains and losses count crossings among those with both held groups improved. Root and surface report the median relative norm.','']
        table(['Space and fit','Body','Fins','Tipward','Inside','Closer','Joint gain / loss','Root','Surface'],rows)
        q=times[times.tag==tag]
        h=q.iloc[0]
        lines+=[f'Assembly used {h.build_cpu:.1f} CPU seconds including {h.probes_cpu:.1f} for observations. The complete sweep used {h.sweep_cpu:.1f} more CPU seconds. The sum was {h.build_wall+h.sweep_wall:.1f} elapsed seconds, with a {max(h.sweep_MiB,h.build_MiB):,.0f} MiB process peak. [Archive]({tag}.npz) · [Timings](timing.csv)','']
    (folder/'tables.md').write_text('\n'.join(lines).strip()+'\n',encoding='utf-8')
