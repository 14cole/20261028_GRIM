"""Rank comparisons. Only held-out families enter the transfer test."""
from run import *
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import itertools
import csv

WIDTHS=[0,2,5,10,30]
TEST=['count','opening','tip']
def level(z,width):
    p=4*np.pi*abs(z)**2
    if not width:return 10*np.log10(p+1e-100),AZ
    # Integrate piecewise-linear power, exact at the half-degree limits of odd widths.
    q=width//2
    weights=np.ones(2*q+1)
    if width%2:
        weights=np.r_[.125,weights,.125]
        weights[[1,-2]]=.875
    else:weights[[0,-1]]=.5
    assert np.isclose(weights.sum(),width)
    h=len(weights)//2
    p=np.lib.stride_tricks.sliding_window_view(p,len(weights),axis=-2)
    return 10*np.log10(p@(weights/width)+1e-100),AZ[h:-h]

def compare(families):
    rows=[]
    levels=[]
    ia,ib=np.triu_indices(10,1)
    for family in families:
        z=np.stack([np.load(HERE/f'{family}{i}.npy') for i in range(10)])
        assert z.shape==(10,3,181,2)
        for width in WIDTHS:
            y,az=level(z,width)
            po,c,r=y.transpose(1,0,2,3)
            d=po-r
            depth=r.max(axis=1,keepdims=True)-r
            if width==0:
                for i,j,p in np.ndindex(po.shape):
                    at=i,j,p
                    levels.append([family,i,1,az[j],0,['VV','HH'][p],r[at],po[at],d[at],depth[at],
                                   abs(c[at]-r[at]),int(abs(d[at])>3)])
                plot(family,po,r,az)
            ref=r[ib]-r[ia]
            pred=po[ib]-po[ia]
            old=c[ib]-c[ia]
            u=abs(c-r)
            accepted=(u[ib]<=.5)&(u[ia]<=.5)&(abs(ref-old)<=.5)
            resolved=accepted&(abs(ref)>abs(ref-old)+1e-8)
            pair,j,p=np.indices(ref.shape)
            table=pd.DataFrame(dict(pair=pair.ravel(),az=az[j.ravel()],pol=np.array(['VV','HH'])[p.ravel()],
                reference=ref.ravel(),prediction=pred.ravel(),movement=abs(ref-old).ravel(),
                screened=accepted.ravel(),resolved=resolved.ravel(),correct=(ref*pred>0).ravel(),
                error_gt3=(abs(ref-pred)>3).ravel()))
            table['family']=family
            table['width']=width
            table['a']=ia[table.pair]
            table['b']=ib[table.pair]
            table['sector']=np.where(table.az>=45,'nose',np.where(table.az<=-45,'tail','side'))
            rows.append(table)
    level_table=pd.DataFrame(levels,columns='family index GHz az el pol ref_dBsm PO_dBsm delta_dB depth_dB movement_dB over3'.split())
    level_table.to_csv(HERE/'levels.csv',index=False)
    level_table['depth']=pd.cut(level_table.depth_dB,[0,10,20,30,40,np.inf],right=False)
    level_table['retained']=level_table.movement_dB<=.5
    level_table.groupby(['family','pol','depth','retained'],observed=True).over3.agg(['size','sum']).to_csv(HERE/'depth.csv')
    return pd.concat(rows,ignore_index=True)

def plot(family,po,r,x):
    fig,axes=plt.subplots(2,2,figsize=(12,5.5),layout='constrained',sharex=True)
    for i,pol in enumerate(['VV','HH']):
        a,b=axes[:,i]
        for j,c in [(0,'#097d83'),(9,'#b95224')]:
            a.plot(x,r[j,:,i],color=c,label=f'EFIE {j}')
            a.plot(x,po[j,:,i],color=c,ls='--',label=f'PO {j}')
            b.plot(x,po[j,:,i]-r[j,:,i],color=c)
        a.set_title(f'{family}  ·  {pol}  ·  1 GHz')
        a.legend(fontsize=8,ncol=4)
        a.set_ylabel('Level (dBsm)')
        b.axhspan(-3,3,color='#9ab7bd',alpha=.25)
        b.set_ylabel('PO − EFIE (dB)')
        b.set_xlabel('Azimuth (degrees)')
    fig.savefig(HERE/f'{family}.png',dpi=135)
    plt.close(fig)

def stats(data):
    data['split']=np.where(data.family.isin(TEST),'test','train')
    data.to_csv(HERE/'pairs.csv.gz',compression={'method':'gzip','mtime':0},float_format='%.10g',index=False)
    part=data[data.resolved].copy()
    part['step']=part.b-part.a
    bounds=[0,1,2,3,5,10,np.inf]
    part['actual_bin']=pd.cut(abs(part.reference),bounds,right=False)
    part['predicted_bin']=pd.cut(abs(part.prediction),bounds,right=False)
    keys=['split','width','pol','sector']
    for name,groups in [('actual',keys+['actual_bin']),('predicted',keys+['predicted_bin']),
                        ('step',['family','width','pol','sector','step']),('family',['family','width','pol']),
                        ('overall',['split','width','pol'])]:
        part.groupby(groups,observed=True).agg(n=('correct','size'),right=('correct','sum'),
            fraction=('correct','mean'),difference_misses=('error_gt3','sum')).to_csv(HERE/(name+'.csv'))
    def scores(g,k):
        m=g[abs(g.prediction)>=k]
        return len(m),int(m.correct.sum()),m.correct.mean(),len(m[['family','pair']].drop_duplicates())
    rule=[]
    for (width,pol,sector),g in part.groupby(['width','pol','sector']):
        train=g[g.split=='train']
        test=g[g.split=='test']
        for k in [0,1,2,3,5,10]:
            a=scores(train,k)
            if a[0]>=100 and a[3]>=15 and a[2]>=.9:break
        else:k=None
        rule.append([width,pol,sector,k,*scores(train,k or 0),*scores(test,k or 0),*scores(test,3)])
    cols='width pol sector threshold'.split()+[prefix+'_'+key for prefix in ['train','test','test3'] for key in ['n','right','fraction','pairs']]
    pd.DataFrame(rule,columns=cols).to_csv(HERE/'rule.csv',index=False)
    print('all, screened, resolved',len(data),data.screened.sum(),len(part))
if __name__=='__main__':
    stats(compare(FAMILIES+['count']))
