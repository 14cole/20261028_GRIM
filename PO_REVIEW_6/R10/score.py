"""Recompute every difference, finding one worst azimuth cut per case and polarization."""
from fields import HERE,read
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
POLS=['VV','HH','VH']
def db(x):
    return 10*np.log10(np.maximum(4*np.pi*abs(x)**2,1e-100))
def chart(suite,name,az,el,f,x,y,chosen,filename):
    fig,axs=plt.subplots(2,3,figsize=(15,6),layout='constrained',sharex=True,gridspec_kw={'height_ratios':[1.4,1]})
    for i,(e,g) in enumerate(chosen):
        a,b=axs[:,i]
        z=x[:,e,g,i]
        t=y[:,e,g,i]
        d=t-z
        a.plot(az,np.where(z<=-1000,np.nan,z),lw=2.7,color='#152e4d',label='Original')
        a.plot(az,np.where(t<=-1000,np.nan,t),ls='--',lw=1.4,color='#c65c23',label='Compiled')
        absent=(z<=-1000)|(t<=-1000)
        if absent.any():
            low=min(z[z>-1000].min(initial=np.inf),t[t>-1000].min(initial=np.inf))
            a.scatter(az[absent],np.full(absent.sum(),low-5 if np.isfinite(low) else -1000),marker='v',s=35,color='#152e4d')
        a.set_title(f'{POLS[i]}   /   {f[g]:.6g} GHz   /   {el[e]:g}° elevation')
        b.plot(az,d,lw=1.2,color='#166955')
        b.axhline(0,lw=.65,color='#152e4d')
        if abs(d).max()>1e-7:
            j=abs(d).argmax()
            b.scatter(az[j],d[j],s=32,color='#9c4119',clip_on=False,zorder=5)
            b.annotate(f'{d[j]:+.3f} dB',xy=(az[j],d[j]),xytext=(12,-12 if d[j]>0 else 8),
                       textcoords='offset points',color='#9c4119')
        if not i:
            a.set_ylabel('Level    dBsm')
            b.set_ylabel('Compiled − original    dB')
        b.set_xlabel('Azimuth    degrees')
        for axis in a,b:
            axis.spines[['top','right']].set_visible(False)
            axis.grid(alpha=.22)
            axis.set_xlim(0,360)
            axis.set_xticks(range(0,361,60))
    fig.legend(*axs[0,0].get_legend_handles_labels(),ncol=2,loc='outside upper center',frameon=False)
    fig.savefig(filename,dpi=115)
    plt.close(fig)
def cuts(suite,costs,agg,bands,levels,misses):
    for name,az,el,f,a,b in read(suite):
        shape,coat=name.split('_')
        meta=dict(suite=suite,shape=shape,coating=coat,triangles=12 if suite=='fins' else 3664)
        x,y=db(a),db(b)
        d=y-x
        dep=x.max(axis=0)-x
        co_peak=x[...,:2].max(axis=(0,3))
        chosen=[]
        def frame(mask,i):
            u,e,g=np.where(mask)
            key=(u,e,g,i)
            return pd.DataFrame(dict(**meta,pol=POLS[i],GHz=f[g],az_deg=az[u],el_deg=el[e],
                        original_dBsm=x[key],compiled_dBsm=y[key],delta_dB=d[key],depth_dB=dep[key],co_depth_dB=co_peak[e,g]-x[key],
                        complex_delta_m=abs(a[key]-b[key]),original_zero=a[key]==0,compiled_zero=b[key]==0))
        for i,p in enumerate(POLS):
            at=abs(d[...,i])
            u,e,g=np.unravel_index(at.argmax(),at.shape)
            chosen.append((e,g))
            take=np.zeros_like(at,dtype=bool)
            take[:,e,g]=True
            t=frame(take,i)
            levels.append(t)
            if (at>1e-6).any():misses.append(frame(at>1e-6,i))
            z=dict(**meta,pol=p,samples=at.size,over3=int((at>3).sum()),over1e6th=int((at>1e-6).sum()),
                unequal=int((a[...,i]!=b[...,i]).sum()),original_zeros=int((a[...,i]==0).sum()),
                compiled_zeros=int((b[...,i]==0).sum()),both_zero=int(((b[...,i]==0)&(a[...,i]==0)).sum()),max_abs_dB=at.max(),max_m=abs(a[...,i]-b[...,i]).max(),
                rel_l2=np.linalg.norm(a[...,i]-b[...,i])/np.linalg.norm(a[...,i]))
            z.update(t.loc[u,['GHz','az_deg','el_deg','original_dBsm','compiled_dBsm','delta_dB','depth_dB','co_depth_dB']].to_dict())
            agg.append(z)
            bins=10*(dep[...,i]//10)
            for lo in np.unique(bins):
                m=at[bins==lo]
                bands.append(dict(**meta,pol=p,depth_from_dB=lo,samples=len(m),over3=(m>3).sum(),
                                   over1e6th=(m>1e-6).sum(),max_abs_dB=m.max()))
        chart(suite,name,az,el,f,x,y,chosen,HERE/f'{suite}_{name}.png')
    for rev in ['original','native']:
        x=pd.read_csv(HERE/f'{suite}_{rev}.csv')
        costs.append(dict(suite=suite,method=rev,cpu_min=x.cumulative_cpu_s.max()/60,
                          elapsed_min=x.cumulative_wall_s.max()/60,peak_MiB=x.peak_MiB.max(),
                          jobs=len(x),looks=(x.frequencies*x.azimuths*x.elevations).sum()))
def main():
    if len(sys.argv)>1:
        _,suite,name,el_index,f_index,dest=sys.argv
        _,az,el,f,a,b=next(t for t in read(suite) if t[0]==name)
        chart(suite,name,az,el,f,db(a),db(b),[(int(el_index),int(f_index))]*3,dest)
        return
    agg,bands,levels,misses,costs=[],[],[],[],[]
    for suite in ['fins','vehicles']:cuts(suite,costs,agg,bands,levels,misses)
    counts=pd.DataFrame(agg)
    counts.to_csv(HERE/'summary.csv',index=False)
    pd.DataFrame(bands).to_csv(HERE/'depth.csv',index=False)
    pd.DataFrame(costs).to_csv(HERE/'costs.csv',index=False)
    pd.concat(levels,ignore_index=True).to_csv(HERE/'azimuth.csv',index=False)
    shifted=pd.concat(misses if misses else [levels[0].iloc[:0]],ignore_index=True)
    shifted.to_csv(HERE/'shifts.csv',index=False)
    shifted[abs(shifted.delta_dB)>3].to_csv(HERE/'misses.csv',index=False)
    print(pd.DataFrame(costs).to_string(index=False))
    print(counts.groupby(['suite','pol']).agg({'samples':'sum','over3':'sum','over1e6th':'sum','max_abs_dB':'max',
                      'max_m':'max','unequal':'sum','original_zeros':'sum','compiled_zeros':'sum'}).to_string())
if __name__=='__main__':main()
