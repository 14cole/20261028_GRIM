"""Score the 3D attached-sheet reference independently of all hybrid predictions."""
from fixtures import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

def db(x):
    assert np.isfinite(x).all() and np.min(abs(x))>0
    return 10*np.log10(4*np.pi*abs(x)**2)

def direct(key,n,f,ext=''):
    return np.load(HERE/f'direct_{key}_{n}_{f}{ext}.npz')

def refs(key,f):
    return np.array([db(direct(key,n,f,x)['amp']) for n,x in [(4,''),(4,'_flip'),(3,''),(3,'_flip')]])

def grid(key,f,R):
    depth=R[0].max(axis=0)-R[0]
    a,b,c=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
    return pd.DataFrame(dict(shape=key,GHz=f,az_deg=a.ravel(),el_deg=b.ravel(),pol=c.ravel(),
             ref_dBsm=R[0].ravel(),depth_dB=depth.ravel(),range_dB=np.ptp(R,axis=0).ravel(),
             screened=np.ptp(R,axis=0).ravel()<=.5))

def draw(key,f,primary,lines,name,threshold,screen):
    fig,axes=plt.subplots(4,3,figsize=(13,8.5),sharex=True,layout='constrained',
                           gridspec_kw=dict(height_ratios=[1.4,1,1.4,1]))
    colors=['#b3591d','#7440a1','#138278','#3472c3']
    for p in range(2):
        for j,el in enumerate(EL):
            hi,lo=axes[2*p:2*p+2,j]
            if not p:hi.set_title(f'{key}   /   {f} GHz   /   +{el:g}° elevation')
            a=primary[:,j,p]
            hi.plot(AZ,a,color='#162c44',lw=2.5,label='Whole EFIE, n=4')
            for (label,field),color in zip(lines.items(),colors):
                b=field[:,j,p]
                hi.plot(AZ,b,color=color,lw=1.35,ls='--',label=label)
                lo.plot(AZ,b-a,color=color,lw=1.3)
            lo.axhspan(-threshold,threshold,color='#c1d8e2',alpha=.45)
            lo.axhline(0,color='#647787',lw=.6)
            bad=~screen[:,j,p]
            hi.scatter(AZ[bad],a[bad],color='black',marker='x',s=19,zorder=6,label='Spread > 0.5 dB')
            if j==0:
                hi.set_ylabel(['VV   dBsm','HH   dBsm'][p])
                lo.set_ylabel('Δ   dB')
            for ax in (hi,lo):
                ax.set(xlim=(0,360),xticks=range(0,361,60))
                ax.spines[['right','top']].set_visible(False)
                ax.grid(alpha=.2)
            if p:lo.set_xlabel('Azimuth   (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/f'{name}_{key}_{f}.png',dpi=128)
    plt.close(fig)

def main():
    frames=[]
    stats=[]
    for key in CASES:
        for f in [3,5]:
            R=refs(key,f)
            df=grid(key,f,R)
            for label,d in zip(['n4_flip','n3','n3_flip','n2'],[*R[1:],db(direct(key,2,f)['amp'])]):
                df[label+'_dBsm']=d.ravel()
                df[label+'_dB']=d.ravel()-df.ref_dBsm
            frames.append(df)
            draw(key,f,R[0],dict(zip(['n=4 reversed','n=3','n=3 reversed'],R[1:])),
                 'ref',.5,np.ptp(R,axis=0)<=.5)
            for path in sorted(HERE.glob(f'direct_{key}_?_{f}*.npz')):
                z=np.load(path)
                stats.append(dict(run=path.stem,**{k:z[k].item() for k in z.files if not z[k].ndim}))
    levels=pd.concat(frames,ignore_index=True)
    levels.to_csv(HERE/'reference.csv',index=False)
    costs=pd.DataFrame(stats)
    costs.to_csv(HERE/'direct_cost.csv',index=False)
    assert costs.relative_residual.max()<1.e-10 and len(costs)==33
    buckets=(levels.depth_dB//10)*10
    out=levels.assign(depth_from_dB=buckets,over3=levels.range_dB>3).groupby(
        ['shape','GHz','pol','depth_from_dB']).agg(samples=('range_dB','size'),screened=('screened','sum'),
        max_range_dB=('range_dB','max'),over3=('over3','sum')).reset_index()
    out.to_csv(HERE/'ref_depth.csv',index=False)
    print(out.groupby(['shape','GHz']).agg(dict(samples='sum',screened='sum',max_range_dB='max',over3='sum')))
    print(out.groupby('depth_from_dB')[['samples','screened','over3']].sum())
    print(levels.iloc[levels.range_dB.idxmax()].to_dict())
    print('n4 bounds',costs[costs.n_phi==48][['peak_MiB','wall_s','condition','relative_residual']].max().to_dict())
    controls=[]
    for n,f,ext in [(2,3,'_other'),(2,3,'_fine'),(4,5,'')]:
        a=direct('one',n,f)['amp']
        b=direct('one',n if ext else 5,f,ext)['amp']
        if ext=='_other':
            assert np.max(abs(db(b)-db(a)))<1.e-8
        delta=db(b)-db(a)
        print(ext or 'n5',np.max(abs(delta)),np.sum(abs(delta)>.5),np.linalg.norm(b-a)/np.linalg.norm(a))
        aa,ee,pp=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
        controls.append(pd.DataFrame(dict(control=ext[1:] or 'n5',GHz=f,az_deg=aa.ravel(),el_deg=ee.ravel(),
                      pol=pp.ravel(),base_dBsm=db(a).ravel(),test_dBsm=db(b).ravel(),delta_dB=delta.ravel(),
                      depth_dB=(db(a).max(axis=0)-db(a)).ravel())))
    pd.concat(controls).to_csv(HERE/'ref_controls.csv',index=False)
if __name__=='__main__':main()
