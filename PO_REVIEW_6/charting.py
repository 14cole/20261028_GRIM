"""Common scoring for external estimates of the thick-fin examples."""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'PO_REVIEW_5/R1'))
from geometry import AZ,EL,CASES

def db(a):
    assert np.isfinite(a).all() and (abs(a)>0).all()
    return 10*np.log10(4*np.pi*abs(a)**2)

def relative(a,b):
    return np.linalg.norm(a-b)/np.linalg.norm(b)

def source(key,f,n=4,suffix=''):
    with np.load(HERE.parent/'PO_REVIEW_5/R1'/f'ref_{key}_{n}_{f}{suffix}.npz') as w:
        return {k:w[k] for k in w.files}

def reference(key,f,loader=source):
    a,e,p=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
    r=db(np.concatenate([loader(key,f,n,v)['amp'] for n,v in [(4,''),(3,''),(3,'_flip')]]))
    assert r.shape==(6,len(AZ),len(EL),2)
    depth=r[0].max(axis=0)-r[0]
    span=np.ptp(r,axis=0)
    df=pd.DataFrame(dict(shape=key,GHz=f,az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel(),
        ref_dBsm=r[0].ravel(),depth_dB=depth.ravel(),depth_from_dB=10*(depth.ravel()//10),
        range_dB=span.ravel(),screened=span.ravel()<=.5))
    return r,df

def record(df,r,method,a):
    assert a.shape==r.shape[1:]
    x=db(a)
    df[method+'_dBsm']=x.ravel()
    df[method+'_dB']=(x-r[0]).ravel()
    df[method+'_worst_dB']=abs(r-x).max(0).ravel()
    df[method+'_best_dB']=abs(r-x).min(0).ravel()
    return x

def report(directory,frames,variants,baseline):
    full=pd.concat(frames,ignore_index=True)
    full.to_csv(directory/'levels.csv',index=False)
    summaries=[]
    for name in variants:
        t=full[['shape','GHz','pol','depth_from_dB','screened']].copy()
        d=abs(full[name+'_dB'])
        compare=abs(full[baseline+'_dB'])
        t['method']=name
        t['over3']=d>3
        t['over_half']=d>.5
        t['over_half_any']=full[name+'_worst_dB']>.5
        t['over3_all']=full[name+'_best_dB']>3
        t['over3_any']=full[name+'_worst_dB']>3
        t['gained']=(compare>3)&(d<=3)
        t['lost']=(compare<=3)&(d>3)
        t['worse']=d>compare
        t['abs_dB']=d
        for label in ['all','screened']:
            part=t if label=='all' else t[t.screened]
            summaries.append(part.assign(scope=label))
    stats=pd.concat(summaries,ignore_index=True)
    keys=['method','scope']
    nums={k:(k,'sum') for k in ['over3','over_half','over_half_any','over3_all','over3_any','gained','lost','worse']}
    for tab,by in [('totals',[]),('summary',['shape','GHz','pol']),('depth',['depth_from_dB','pol'])]:
        z=stats.groupby(keys+by).agg(n=('abs_dB','size'),max_abs_dB=('abs_dB','max'),
                          median_abs_dB=('abs_dB','median'),**nums).reset_index()
        z.to_csv(directory/(tab+'.csv'),index=False)
        if not by:print(z.round(5).to_string(index=False))
    return full

def chart(directory,prefix,key,f,r,lines,threshold,ref_name='Whole EFIE'):
    fig,axs=plt.subplots(4,3,figsize=(13.8,8.7),layout='constrained',sharex=True,
                       gridspec_kw={'height_ratios':[1.55,1.,1.55,1.]})
    for j,e in enumerate(EL):
        for k,pol in enumerate(['VV','HH']):
            hi,lo=axs[2*k:2*k+2,j]
            if k==0:hi.set_title(f'{key}     /     {f} GHz     /     {e:g}° elevation',fontsize=12)
            ref=r[0,:,j,k]
            hi.plot(AZ,ref,lw=2.6,color='#122b49',label=ref_name)
            lo.axhspan(-threshold,threshold,color='#e3f1ed')
            lo.axhline(0,lw=.7,color='#334455')
            for (label,x),c,style in zip(lines.items(),['#c45321','#167755','#7439ad'],['--','-',':']):
                b=x[:,j,k]
                hi.plot(AZ,b,lw=1.45,color=c,ls=style,label=label)
                lo.plot(AZ,b-ref,lw=1.25,color=c,ls=style)
            keep=np.ptp(r[:,:,j,k],axis=0)>.5
            hi.scatter(AZ[keep],ref[keep],color='#182431',marker='x',s=12,lw=.9,label='Spread > 0.5 dB',zorder=5)
            if not j:
                hi.set_ylabel(pol+'   dBsm')
                lo.set_ylabel('Signed error   (dB)')
            for ax in (hi,lo):
                ax.set_xlim(0,360)
                ax.set_xticks(range(0,361,60))
                ax.grid(alpha=.2)
                ax.spines[['top','right']].set_visible(False)
            if k:lo.set_xlabel('Azimuth   (degrees)')
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(directory/f'{prefix}_{key}_{f}.png',dpi=125)
    plt.close(fig)
