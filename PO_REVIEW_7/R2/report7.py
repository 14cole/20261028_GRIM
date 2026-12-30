"""Reconstruct and score the stored complex fields. No solver imports."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from lips7 import EXTRA,AZ
HERE=Path(__file__).resolve().parent
PREV=HERE.parents[1]/'PO_REVIEW_6/R2'
sys.path.insert(0,str(PREV))
from targets import CASES
import score as r6
r6.HERE=HERE
from score import db,plt
METHODS=('new','retry','raw','union','union_flip')

def frame(group,key,f,el,bounce):
    a,p=np.meshgrid(AZ,['VV','HH'],indexing='ij')
    return pd.DataFrame(dict(group=group,case=key,GHz=f,el_deg=el,bounce=bounce,az_deg=a.ravel(),pol=p.ravel()))

def prisms(group,targets):
    legacy=group=='prior'
    prefix='' if legacy else 'extra_'
    files={k:np.load(HERE/(prefix+k+'.npz')) for k in METHODS}
    if legacy:files['old']=np.load(PREV/'base.npz')
    log,x=[],[]
    for key in targets:
        f,el=targets[key][6:8]
        for label in ('one','auto'):
            q=frame(group,key,f,el,label)
            start=key+'_'+label+'_'
            for method,z in files.items():
                q[method+'_dBsm']=db(z[start+'amp']).ravel()
                q[method+'_repeat_dB']=db(z[start+'batch']).ravel()-q[method+'_dBsm']
                meta={k[len(start):]:z[k].item() for k in z.files if k.startswith(start) and k[len(start):] not in ('amp','batch')}
                log.append(dict(group=group,case=key,bounce=label,method=method,**meta))
            x.append(q)
    for z in files.values():z.close()
    return pd.concat(x,ignore_index=True),log

def pipes():
    x=[]
    with np.load(HERE/'pipes.npz') as z:
        for width in [150,180]:
            q=frame('pipe',f'pipe{width}',2.8,23.,'one')
            for method in METHODS:
                q[method+'_dBsm']=db(z[method+'_'+str(width)]).ravel()
            x.append(q)
    return pd.concat(x,ignore_index=True)

def whole(p):
    vals=[]
    for key,grids in [('F',2),('G',3)]:
        arrays=[]
        for n in range(grids):
            with np.load(PREV/f'whole_{key}_{n}.npz') as z:
                np.testing.assert_array_equal(z['az'],AZ)
                arrays.extend(db(z['amp'][:,:,0,:2]))
        q=p[p.case==key].copy()
        q['group']='whole'
        q['whole_dBsm']=np.tile(arrays[-2].ravel(),2)
        q['range_dB']=np.tile(np.ptp(arrays[-4:],axis=0).ravel(),2)
        q['range_all_dB']=np.tile(np.ptp(arrays,axis=0).ravel(),2)
        vals.append(q)
    return pd.concat(vals,ignore_index=True)

def finish(df,ref):
    df['depth_dB']=df.groupby(['case','bounce','pol'])[ref+'_dBsm'].transform('max')-df[ref+'_dBsm']
    df['depth_from_dB']=10*(df.depth_dB//10)
    if ref=='union':df['range_dB']=abs(df.union_dBsm-df.union_flip_dBsm)
    df['screened']=df.range_dB<=.5
    for key in [*METHODS,'old']:
        if key+'_dBsm' in df:df[key+'_dB']=df[key+'_dBsm']-df[ref+'_dBsm']
    return df

def score(df):
    v=[]
    for method in ['old','new','retry','raw','union','union_flip']:
        z=df[df[method+'_dBsm'].notna()].copy()
        z['method']=method
        base=abs(z.new_dB)
        z['err']=abs(z[method+'_dB'])
        z['miss']=z.err>3.
        z['gain']=(base>3)&~z.miss
        z['loss']=(base<=3)&z.miss
        z['worse']=z.err>base+1.e-6
        z['list']=abs(z[method+'_repeat_dB'])
        v.append(z)
    d=pd.concat(v,ignore_index=True)
    d=pd.concat([d.assign(scope='all'),d[d.screened].assign(scope='screened')],ignore_index=True)
    for key,extra in [('totals',[]),('summary',['case','bounce','pol']),('depth',['depth_from_dB','pol'])]:
        t=d.groupby(['group','scope','method']+extra).agg(n=('miss','size'),miss=('miss','sum'),
           max_abs_dB=('err','max'),gain_vs_new=('gain','sum'),loss_vs_new=('loss','sum'),worse_vs_new=('worse','sum'),
           max_list_dB=('list','max'))
        if not extra:print(t.round(4).to_string(),flush=True)
        t.to_csv(HERE/(key+'.csv'))

def charts(df):
    r6.names.update(old='596312f7',new='41aabfea',raw='Geometry trial',union='One solid')
    r6.styles.update(old=('#b86516','-.'),new=('#a63721','--'),raw=('#168063','-'))
    for key in [*CASES,*EXTRA]:
        d=df[df.group.isin(['prior','extra'])]
        r6.plot(d,key,'union','One solid',('old','new','raw') if key in CASES else ('new','raw'))
    for key in ['F','G']:
        r6.plot(df[df.group=='whole'],key,'whole','Whole EFIE',('old','new','raw'))
    q=df[df.group=='pipe'].copy()
    fig,axes=plt.subplots(4,2,figsize=(12,9),sharex=True,layout='constrained',
                         gridspec_kw={'height_ratios':[1.5,1.,1.5,1.]})
    for k,width in enumerate([150,180]):
        for j,pol in enumerate(['VV','HH']):
            d=q[(q.case==f'pipe{width}')&(q.pol==pol)]
            hi,lo=axes[j*2:j*2+2,k]
            if not j:hi.set_title(f'{width} µm wall   /   2.8 GHz   /   23° elevation   /   one bounce')
            hi.plot(AZ,d.union_dBsm,label='One solid',lw=2.8,color='#153453')
            lo.axhspan(-3,3,color='#dbf0e9')
            lo.axhline(0,color='#263949',lw=.8)
            for a in ['new','raw']:
                c,ls=r6.styles[a]
                hi.plot(AZ,d[a+'_dBsm'],color=c,ls=ls,lw=1.4,label=r6.names[a])
                lo.plot(AZ,d[a+'_dB'],color=c,ls=ls,lw=1.4)
            over=~d.screened
            hi.scatter(AZ[over.values],d[over].union_dBsm,marker='x',s=15,color='#202126',label='Spread > 0.5 dB',zorder=6)
            if not k:
                hi.set_ylabel(pol+'   dBsm')
                lo.set_ylabel('Signed difference (dB)')
            if j:lo.set_xlabel('Azimuth (degrees)')
            for ax in [hi,lo]:
                ax.set_xlim(0,360)
                ax.set_xticks(range(0,361,60))
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.23)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/'pipes.png',dpi=120)
    plt.close(fig)

if __name__=='__main__':
    a,log=prisms('prior',CASES)
    b,cost=prisms('extra',EXTRA)
    whole_set=finish(whole(a),'whole')
    x=finish(pd.concat([a,b,pipes()],ignore_index=True),'union')
    d=pd.concat([x,whole_set],ignore_index=True)
    d.to_csv(HERE/'levels.csv',index=False)
    pd.DataFrame(log+cost).to_csv(HERE/'runs.csv',index=False)
    c=pd.concat([pd.read_csv(HERE/f'time_{method}.csv') for method in ['new','retry','raw','union']])
    c.groupby('method').agg(n=('case','size'),cpu_s=('cpu_s','sum'),wall_s=('wall_s','sum'),
                             peak_MiB=('peak_MiB','max')).to_csv(HERE/'cost.csv')
    score(d)
    charts(d)
