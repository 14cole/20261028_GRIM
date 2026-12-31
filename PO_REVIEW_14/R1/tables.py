"""Report every sampled combination, and separately count repeated samples."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
AZ=np.arange(0,360,5)
EL=np.array([-60,0,60])
POL=['VV','HH']
PHI,TH,POLGRID=np.meshgrid(AZ,EL,POL,indexing='ij')
F=[10000.,10000.028]

def save(out,filename,x,make):
    dest=out/filename
    if make:x.to_csv(dest,index=False)
    pd.testing.assert_frame_equal(x.reset_index(drop=True),pd.read_csv(dest),check_dtype=False,
        rtol=1.e-8,atol=2.e-10)

def tile(v):
    if v.ndim==2:v=v[None]
    assert v.shape[1:]==(3,2) and len(v) in (1,3,18,72)
    return np.tile(v,(72//len(v),1,1))

def electric(j):
    z=np.load(ROOT/['PO_REVIEW_12/R9/346.npz','PO_REVIEW_13/R9/wall.npz'][j])
    np.testing.assert_allclose(z['orders'].sum(0),z['bare'][:18],atol=1.e-13)
    return z['orders'][:,:3]

def smooth(j):
    if j:
        z=np.load(ROOT/'PO_REVIEW_13/R9/smooth.npz')
        np.testing.assert_allclose(z['orders'].sum(1),z['amp'],atol=1.e-13)
        return z['orders']
    path=ROOT/'PO_REVIEW_11/R2'
    return np.stack([np.load(path/f'{s}_10_12.npz')['increments'] for s in ['cfie','efie']])

def db(x):return 10*np.log10(4*np.pi*abs(x)**2)
def levels(f,part,method,x,controls,original=None):
    r=np.stack([tile(y) for y in controls])
    x=tile(x)
    if original is None:original=x
    base=tile(original)
    y=r[0]
    depth=db(y).max(axis=(0,1),keepdims=True)-db(y)
    delta=db(x)-db(y)
    before=db(base)-db(y)
    hit=abs(delta)>3
    was=abs(before)>3
    d=dict(az_deg=PHI,el_deg=TH,pol=POLGRID,reference_dBsm=db(y),spread_dB=np.ptp(db(r),axis=0),
           depth_dB=depth,depth_bin=10*np.floor(np.maximum(depth,0)/10).astype(int),
           level_dBsm=db(x),delta_dB=delta,phase_error_deg=np.angle(x/y,deg=True),
           difference_mm=1000*abs(x-y),change_dB=db(x)-db(base),over3=hit,
           over_half=abs(delta)>.5,gained=was&~hit,lost=hit&~was,
           worse=abs(delta)>abs(before)+1.e-8)
    data=pd.DataFrame({k:v.ravel() for k,v in d.items()})
    return data.assign(MHz=f,part=part,method=method)

def record(rows,f,method,modes,ref,base):
    for part,k in [('total',None),('pair',6)]:
        get=lambda z:z.sum(0) if k is None else z[k]
        rows.append(levels(f,part,method,get(modes),[get(y) for y in ref],get(base)))

def count(data,keys):
    return data.groupby(keys,sort=False).agg(samples=('over3','size'),over3=('over3','sum'),
        over_half=('over_half','sum'),max_dB=('delta_dB',lambda a:abs(a).max()),
        max_phase_deg=('phase_error_deg',lambda a:abs(a).max()),max_mm=('difference_mm','max'),
        max_shift_dB=('change_dB',lambda a:abs(a).max()),gained=('gained','sum'),
        lost=('lost','sum'),worse=('worse','sum')).reset_index()

def report(out,rows,make):
    d=pd.concat(rows,ignore_index=True)
    assert np.isfinite(d.select_dtypes('number')).all().all()
    keys=['part','method','MHz']
    assert d.groupby(keys).size().eq(432).all()
    save(out,'levels.csv.gz',d,make)
    save(out,'cuts.csv',d[d.az_deg==0],make)
    save(out,'counts.csv',count(d,keys),make)
    save(out,'depth.csv',count(d,keys+['depth_bin']),make)
    if d.MHz.nunique()==2:
        a=d[(d.MHz==F[0])&d.method.isin(d[d.MHz==F[1]].method)].reset_index(drop=True)
        b=d[d.MHz==F[1]].reset_index(drop=True)
        ids=['part','method','az_deg','el_deg','pol']
        pd.testing.assert_frame_equal(a[ids],b[ids])
        shifts=a[ids].assign(start_dBsm=a.level_dBsm,end_dBsm=b.level_dBsm,
            shift_dB=b.level_dBsm-a.level_dBsm,start_down_dB=a.depth_dB,
            ref_shift_dB=b.reference_dBsm-a.reference_dBsm)
        save(out,'steps.csv.gz',shifts,make)
        diff=shifts.groupby(['part','method'],sort=False).agg(max_dB=('shift_dB',lambda a:abs(a).max()),
            over3=('shift_dB',lambda a:(abs(a)>3).sum())).reset_index()
        save(out,'sensitivity.csv',diff,make)
    return d

def draw(out,filename,d,methods,title,refname='Smooth combined'):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(4,3,figsize=(13.3,8.7),layout='constrained',sharex=True,
                       gridspec_kw={'height_ratios':[1.3,1,1.3,1]})
    for i,pol in enumerate(POL):
        for j,el in enumerate(EL):
            a,b=ax[2*i:2*i+2,j]
            a.set_title(f'{el:+d}°   {pol}' if el else f'0°   {pol}',fontsize=10)
            b.axhspan(-3,3,color='#dceae4',alpha=.85)
            b.axhline(0,color='#202f32',lw=.7)
            for k,key in enumerate(methods):
                t=d[(d.method==key)&(d.el_deg==el)&(d.pol==pol)]
                np.testing.assert_array_equal(t.az_deg,AZ)
                if k==0:a.plot(AZ,t.reference_dBsm,color='#122835',lw=2.6,label=refname)
                style=dict(linestyle=['--','-.',':','-','--'][k],lw=[1.7,1.6,2.,1.,1.][k],
                    color=['#a35220','#00766f','#7b4798','#4579bd','#926b12'][k])
                a.plot(AZ,t.level_dBsm,label=key,**style)
                b.plot(AZ,t.delta_dB,**style)
            for r in (a,b):
                r.ticklabel_format(axis="y",style="plain",useOffset=False)
                r.set_xticks([0,90,180,270,355])
                r.grid(alpha=.2);r.set_xlim(0,355)
                r.margins(y=.17)
            if i:b.set_xlabel('Azimuth (deg)')
            if not j:a.set_ylabel('Level (dBsm)');b.set_ylabel('Difference (dB)')
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',
               ncol=len(methods)+1,frameon=False,title=title)
    fig.savefig(out/filename,dpi=135)
    plt.close(fig)
