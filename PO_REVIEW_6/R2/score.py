"""Process the saved complex fields without GRIM or any external solver."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from targets import CASES,AZ

HERE=Path(__file__).resolve().parent
METHODS=('base','ray','ribbon','union','union_flip')
FP=('base','ribbon','union')
names={'base':'Submitted','ray':'Ray','ribbon':'Ray + gap check','union':'One solid','union_flip':'One solid, flipped'}
styles={'base':('#b4421f','--'),'ribbon':('#187449','-'),'union':('#774399',':')}


def db(a):
    assert np.all(np.isfinite(a)) and np.all(abs(a)>0)
    return 10*np.log10(4*np.pi*abs(a)**2)


def fields():
    files={m:np.load(HERE/f'{m}.npz') for m in METHODS}
    levels,log=[],[]
    for key in CASES:
        f,el=CASES[key][6:8]
        for bounce in ('one','auto'):
            prefix=f'{key}_{bounce}_'
            common=dict(case=key,GHz=f,bounce=bounce,el_deg=el)
            a,p=np.meshgrid(AZ,['VV','HH'],indexing='ij')
            x=pd.DataFrame(dict(**common,az_deg=a.ravel(),pol=p.ravel()))
            for mode,z in files.items():
                meta={k[len(prefix):]:z[k].item() for k in z.files if k.startswith(prefix)
                      and k[len(prefix):] not in ('amp','batch')}
                assert meta.pop('el')==el and meta.pop('GHz')==f
                log.append(dict(**common,method=mode,**meta))
                level=db(z[prefix+'amp'])
                x[mode+'_dBsm']=level.ravel()
                x[mode+'_batch_dBsm']=db(z[prefix+'batch']).ravel()
                x[mode+'_repeat_dB']=x[mode+'_batch_dBsm']-x[mode+'_dBsm']
                if mode=='union':
                    x['depth_dB']=(level.max(axis=0)-level).ravel()
            levels.append(x)
    for z in files.values():z.close()
    pd.DataFrame(log).to_csv(HERE/'cost.csv',index=False)
    return pd.concat(levels,ignore_index=True)


def physical(raw):
    log,parts=[],[]
    for key,n in [('F',1),('G',2)]:
        data=[]
        for j in range(n+1):
            with np.load(HERE/f'whole_{key}_{j}.npz') as z:
                assert z['GHz']==CASES[key][6] and z['el']==CASES[key][7]
                np.testing.assert_array_equal(z['az'],AZ)
                levels=db(z['amp'][:,:,0,:2])
                data.extend(levels)
                log.append(dict(case=key,grid=j,triangles=int(z['triangles']),unknowns=int(z['diag'][0,1]),
                   median_edge_mm=z['edge_mm'][0],max_edge_mm=z['edge_mm'][1],EFIE_rcond=z['diag'][0,4],
                   CFIE_rcond=z['diag'][1,4],cpu_s=z['diag'][-1,3],wall_s=float(z['wall_s']),
                   peak_MiB=float(z['peak_MiB'])))
        bundle=np.array(data)
        ref=bundle[-2]
        for b in ('one','auto'):
            x=raw[(raw.case==key)&(raw.bounce==b)].copy()
            x['whole_dBsm']=ref.ravel()
            for i,a in enumerate(bundle):
                x[f'grid{i//2}_'+('EFIE' if i%2==0 else 'CFIE')+'_dBsm']=a.ravel()
            x['depth_dB']=(ref.max(axis=0)-ref).ravel()
            x['range_dB']=np.ptp(bundle[-4:],axis=0).ravel()
            x['range_all_dB']=np.ptp(bundle,axis=0).ravel()
            parts.append(x)
    pd.DataFrame(log).to_csv(HERE/'whole_cost.csv',index=False)
    return pd.concat(parts,ignore_index=True)


def metrics(df,ref,modes,tag):
    df['depth_from_dB']=10*(df.depth_dB//10)
    df['screened']=df.range_dB<=.5
    parts=[]
    for mode in modes:
        df[mode+'_dB']=df[mode+'_dBsm']-df[ref+'_dBsm']
        delta=abs(df[mode+'_dB'])
        old=abs(df.base_dB)
        t=df[['case','GHz','pol','bounce','depth_from_dB','screened']].copy()
        t['method']=mode
        t['abs_dB']=delta
        t['over3']=delta>3.
        t['gain']=(old>3)&(delta<=3)
        t['loss']=(old<=3)&(delta>3)
        t['worse']=delta>old+1.e-6
        t['repeat']=abs(df[mode+'_repeat_dB'])
        t['shift']=t['repeat']>1.e-6
        t['large']=t['repeat']>3.
        t['impact_dB']=abs(df[mode+'_dBsm']-df.base_dBsm)
        parts.append(t.assign(scope='all'))
        parts.append(t[t.screened].assign(scope='screened'))
    df.to_csv(HERE/(tag+'levels.csv'),index=False)
    tab=pd.concat(parts,ignore_index=True)
    for name,more in [('summary',['case','GHz','pol']),('depth',['depth_from_dB','pol']),('totals',[])]:
        keys=['scope','bounce','method']+more
        scores=tab.groupby(keys).agg(n=('abs_dB','size'),over3=('over3','sum'),max_dB=('abs_dB','max'),
                  median_dB=('abs_dB','median'),gain=('gain','sum'),loss=('loss','sum'),worse=('worse','sum'),
                  max_repeat_dB=('repeat','max'),shift=('shift','sum'),repeat_over3=('large','sum'),
                  max_impact_dB=('impact_dB','max')).reset_index()
        scores.to_csv(HERE/(tag+name+'.csv'),index=False)
        if not more:print(scores.round(4).to_string(index=False))


def plot(frame,key,ref,base_label,modes):
    fig,axs=plt.subplots(4,2,figsize=(12.4,9.2),sharex=True,layout='constrained',
                        gridspec_kw={'height_ratios':[1.4,1.,1.4,1.]})
    for j,b in enumerate(('one','auto')):
        for k,pol in enumerate(('VV','HH')):
            z=frame[(frame.case==key)&(frame.bounce==b)&(frame.pol==pol)]
            top,under=axs[2*k:2*k+2,j]
            r=z[ref+'_dBsm'].to_numpy()
            if k==0:
                top.set_title(f"{key}   /   {z.GHz.iat[0]:g} GHz   /   {z.el_deg.iat[0]:g}°   /   "+
                              ('one bounce' if not j else 'automatic bounces'))
            top.plot(AZ,r,color='#153453',lw=2.8,label=base_label)
            under.axhspan(-3.,3.,color='#dbf0e9')
            under.axhline(0,color='#263949',lw=.8)
            for mode in modes:
                color,ls=styles[mode]
                top.plot(AZ,z[mode+'_dBsm'],color=color,lw=1.35,ls=ls,label=names[mode])
                under.plot(AZ,z[mode+'_dB'],color=color,lw=1.35,ls=ls)
            bad=~z.screened.to_numpy()
            top.scatter(AZ[bad],r[bad],s=16,marker='x',color='#202126',zorder=6,label='Spread > 0.5 dB')
            if not j:
                top.set_ylabel(f'{pol}   dBsm')
                under.set_ylabel('Signed difference   (dB)')
            if k:under.set_xlabel('Azimuth (degrees)')
            for ax in (top,under):
                ax.set_xlim(0,360)
                ax.set_xticks(range(0,361,60))
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.23)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',frameon=False,ncol=5)
    fig.savefig(HERE/f'{ref}_{key}.png',dpi=120)
    plt.close(fig)


if __name__=='__main__':
    x=fields()
    y=physical(x)
    x['range_dB']=abs(x.union_dBsm-x.union_flip_dBsm)
    metrics(x,'union',('base','ray','ribbon','union_flip'),'')
    metrics(y,'whole',FP,'whole_')
    for key in CASES:plot(x,key,'union','One solid',('base','ribbon'))
    for key in 'FG':plot(y,key,'whole','Whole EFIE',FP)
