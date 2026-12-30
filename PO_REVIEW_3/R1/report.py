"""Screen EFIE/CFIE refinement jointly, then check coverage against the original measurements."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
prev=pd.read_csv(HERE.parents[1]/'PO_REVIEW_2/R5/levels.csv')
def db(x):
    return 10*np.log10(4*np.pi*abs(x)**2+1e-100)

def evaluate(model,f):
    tag=f'{model}_{f}'
    lo,hi=[np.load(HERE/f'{tag}_{n}.npz') for n in [2,3]]
    az,el=lo['az'],lo['el']
    field=np.concatenate([lo['amp'],hi['amp']])[...,:2]
    assert field.shape==(4,len(az),len(el),2)
    levels=db(field)
    spread=np.ptp(levels,axis=0)
    ix=pd.MultiIndex.from_product([az,el,['VV','HH']],names=['az_deg','el_deg','pol'])
    df=ix.to_frame(index=False)
    if model=='almond':
        other=prev[prev.GHz==f].set_index(ix.names).loc[ix]
        assert np.max(abs(levels[2].ravel()-other.efie_4536.values))<1e-7
        po=other.po_4536.values.reshape(field.shape[1:])
        ref=other.m1.values.reshape(po.shape)
        df['scaled_measurement']=other.m2.values
    else:
        stock=np.load(HERE/f'{tag}_po.npz')
        po=db(stock['amp'])
        assert np.array_equal(az,stock['az']) and np.array_equal(el,stock['el'])
        ref=levels[2]
    depth=ref.max(axis=0,keepdims=True)-ref
    df=df.assign(model=model,GHz=f,n1=int(lo['triangles']),n2=int(hi['triangles']),
        reference_dBsm=ref.ravel(),depth_dB=depth.ravel(),spread_dB=spread.ravel(),
        efie_coarse=levels[0].ravel(),cfie_coarse=levels[1].ravel(),
        efie=levels[2].ravel(),cfie=levels[3].ravel(),po=po.ravel(),screen=(spread.ravel()<=.5),
        efie_mesh_m=abs(field[0]-field[2]).ravel(),eq_change_m=abs(field[3]-field[2]).ravel())
    for col in ['efie','cfie','po']:
        df[col+'_delta']=df[col]-df.reference_dBsm
    fig,axes=plt.subplots(len(el)*2,2,figsize=(12,len(el)*5.2),layout='constrained',sharex=True)
    for j,p in np.ndindex(len(el),2):
        top,bottom=axes[j*2:j*2+2,p]
        at=slice(None),j,p
        top.set_title(f"{f:g} GHz · {el[j]:g}° elevation · {('VV','HH')[p]}")
        bottom.axhspan(-3,3,color='#e3ecec')
        if model=='almond':top.plot(az,ref[at],color='black',lw=1.8,label='Austin m1')
        for x,name,color in [(po,'PO','#bb5324'),(levels[2],'EFIE','#136382'),(levels[3],'CFIE','#619641')]:
            top.plot(az,x[at],color=color,label=name,lw=1.3)
            if model=='almond' or name!='EFIE':
                bottom.plot(az,x[at]-ref[at],color=color,lw=1.2)
        failed=spread[at]>.5
        bottom.scatter(az[failed],(po[at]-ref[at])[failed],facecolors='none',edgecolors='#202038',s=28)
        for a in [top,bottom]:a.grid(alpha=.18)
        if not p:
            top.set_ylabel('Level (dBsm)')
            bottom.set_ylabel('Difference from '+('m1' if model=='almond' else 'EFIE')+' (dB)')
        if j==len(el)-1:bottom.set_xlabel('Azimuth (degrees)')
    axes[0,0].legend(fontsize=8,ncol=2)
    fig.suptitle(model.capitalize()+' · open circles mark a four-solution range over 0.5 dB')
    fig.savefig(HERE/f'{tag}.png',dpi=135)
    plt.close(fig)
    return df

if __name__=='__main__':
    data=pd.concat([evaluate(m,f) for m in ['almond','four','wing']
                    for f in ([3.5,5.125,7] if m=='almond' else [1,3])],ignore_index=True)
    data.to_csv(HERE/'levels.csv',index=False)
    stats=data.assign(po_miss=data.po_delta.abs()>3,efie_miss=data.efie_delta.abs()>3,
                      cfie_miss=data.cfie_delta.abs()>3,depth_start=(data.depth_dB//10).astype(int)*10)
    keys=['model','GHz','pol','screen']
    for name,extra in [('summary',[]),('depth',['depth_start'])]:
        stats.groupby(keys+extra).agg(n=('po','size'),po_over3=('po_miss','sum'),
                     efie_over3=('efie_miss','sum'),cfie_over3=('cfie_miss','sum'),
                     median_range=('spread_dB','median')).reset_index().to_csv(HERE/f'{name}.csv',index=False)
    print(stats.groupby(['model','screen']).agg(n=('po','size'),po_over3=('po_miss','sum'),
                     efie_over3=('efie_miss','sum'),cfie_over3=('cfie_miss','sum')))
    print(stats[(stats.model=='almond')&stats.screen&stats.efie_miss].sort_values('depth_dB').head(3).to_string(index=False))
