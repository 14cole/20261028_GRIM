"""Physical model comparison. Each reference keeps its own mesh screen."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R1'))
import geometry as g
from score import level,read,frame
SHEET=HERE.parents[1]/'PO_REVIEW_4/R2'


def plot(key,f,ref,tests,good):
    fig,axs=plt.subplots(4,3,figsize=(13.3,8.1),sharex=True,layout='constrained',
            gridspec_kw={'height_ratios':[1.3,1,1.3,1]})
    for col,e in enumerate(g.EL):
        for j,pol in enumerate(('VV','HH')):
            hi,lo=axs[2*j:2*j+2,col]
            if not j:hi.set_title(f'{key}   /   {f} GHz   /   {e:g}° elevation')
            r=ref[:,col,j]
            hi.plot(g.AZ,r,color='#19314d',lw=2.0,label='Solid')
            lo.axhspan(-3.,3.,color='#e0eae6')
            lo.axhline(0,color='#19314d',lw=.8)
            for (label,x),color,style in zip(tests.items(),['#bc5426','#287d74'],['--',':']):
                b=x[:,col,j]
                hi.plot(g.AZ,b,lw=1.7,color=color,ls=style,label=label)
                lo.plot(g.AZ,b-r,lw=1.6,color=color,ls=style)
            bad=~good[:,col,j]
            hi.scatter(g.AZ[bad],r[bad],marker='x',color='#151925',lw=1.2,s=16,
                       zorder=9,label='Either spread > 0.5 dB')
            if not col:
                hi.set_ylabel(pol+'   dBsm')
                lo.set_ylabel('Δ   dB')
            if j:lo.set_xlabel('Azimuth (degrees)')
            for ax in hi,lo:
                ax.set(xlim=(0,360),xticks=range(0,361,60))
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.2)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/f'{key}_{f}.png',dpi=128)
    plt.close(fig)


def get_mesh_cost(path,method,key,n,f):
    with np.load(path) as x:
        return dict(method=method,shape=key,n=n,GHz=f,triangles=int(x['triangles']),
             unknowns=int(x['unknowns'] if 'unknowns' in x else x['count']),
             cpu_s=float(x['cpu_s']) if 'cpu_s' in x else None,
             wall_s=float(x['wall_s']),peak_MiB=float(x['peak_MiB']))


def study(key,f,costs,adjusted=True):
    # On the n=4 grid all case azimuths coincide with the sheet's body mesh.
    phi=g.layout(key,4)[1]
    assert len(phi)==48
    np.testing.assert_allclose(np.sort(np.mod(np.round(phi*24/np.pi,10),48)),np.arange(48),rtol=0,atol=1.e-9)
    solid=np.concatenate([level(read(key,n,f,suffix)['amp']) for n,suffix in [(4,''),(3,''),(3,'_flip')]],axis=0)
    sheet=np.stack([level(np.load(SHEET/f'direct_{key}_{n}_{f}{suffix}.npz')['amp'])
                    for n,suffix in ((4,''),(4,'_flip'),(3,''),(3,'_flip'))])
    costs.append(get_mesh_cost(HERE.parent/'R1'/f'ref_{key}_4_{f}.npz','solid_both',key,4,f))
    costs.append(get_mesh_cost(SHEET/f'direct_{key}_4_{f}.npz','sheet_E',key,4,f))
    r=solid[0]
    d=frame(key,f,r)
    d['solid_range_dB']=np.ptp(solid,axis=0).ravel()
    d['sheet_range_dB']=np.ptp(sheet,axis=0).ravel()
    d['screened']=(d.solid_range_dB<=.5)&(d.sheet_range_dB<=.5)
    d['sheet_dBsm']=sheet[0].ravel()
    d['sheet_dB']=d.sheet_dBsm-d.ref_dBsm
    d['miss']=d.sheet_dB.abs()>3
    d['over_half']=d.sheet_dB.abs()>.5
    # All 4×6 mesh/equation pairings, preserving their original signs.
    pairs=sheet[:,None]-solid[None,:]
    d['min_delta_dB']=pairs.min(axis=(0,1)).ravel()
    d['max_delta_dB']=pairs.max(axis=(0,1)).ravel()
    d['all_pairs_over3']=(abs(pairs).min(axis=(0,1))>3).ravel()
    d['any_pair_over3']=(abs(pairs).max(axis=(0,1))>3).ravel()
    tests={'Sheet':sheet[0]}
    if key=='one' and adjusted:
        for n in 3,4:
            path=HERE/f'adjusted_{n}_{f}.npz'
            costs.append(get_mesh_cost(path,'adjusted_E',key,n,f))
            adj=level(np.load(path)['amp'])
            d[f'adjusted{n}_dBsm']=adj.ravel()
            d[f'adjusted{n}_dB']=adj.ravel()-r.ravel()
            d[f'tip{n}_shift_dB']=(adj-sheet[0 if n==4 else 2]).ravel()
            if n==4:tests['Sheet with matched tip']=adj
    if adjusted:plot(key,f,r,tests,d.screened.to_numpy().reshape(r.shape))
    return d


def shared_body(key):
    # Verify equality of actual n=4 triangles away from the footprint.
    sys.path.insert(0,str(SHEET))
    import fixtures as thin
    surface=g.exterior(key,4)
    shell=surface[np.linalg.norm(surface[:,:,:2],axis=2).max(axis=1)<=g.R+1e-9]
    def as_set(t):
        return {tuple(sorted(map(tuple,face))) for face in t.round(11)}
    a,b=as_set(shell),as_set(thin.body(4))
    assert not (a-b) and len(b-a)==32*g.CASES[key][0]
    return len(a)


def main():
    for key in g.CASES:print('Common body triangles',key,shared_body(key))
    costs=[]
    df=pd.concat([study(k,f,costs) for k in g.CASES for f in (3,5)],ignore_index=True)
    df['depth_from_dB']=10*(df.depth_dB//10)
    df['sheet_abs_dB']=df.sheet_dB.abs()
    df.to_csv(HERE/'levels.csv',index=False)
    pd.DataFrame(costs).to_csv(HERE/'costs.csv',index=False)
    for name,keys in [('summary',['shape','GHz','pol']),('depth',['shape','GHz','pol','depth_from_dB'])]:
        rows=[]
        for scope,frame0 in [('all',df),('screened',df[df.screened])]:
            totals=frame0.groupby(keys).agg(samples=('shape','size'),over_half=('over_half','sum'),over3=('miss','sum'),
                     all_pairs_over3=('all_pairs_over3','sum'),any_pair_over3=('any_pair_over3','sum'),
                     median_abs_dB=('sheet_abs_dB','median'),max_abs_dB=('sheet_abs_dB','max')).reset_index()
            totals['scope']=scope
            rows.append(totals)
            print(scope,totals.groupby(keys[:2] if name=='summary' else 'depth_from_dB')[
                  ['samples','over_half','over3','all_pairs_over3','any_pair_over3']].sum())
        pd.concat(rows).to_csv(HERE/(name+'.csv'),index=False)
    control=df[df['shape']=='one'].copy()
    control['adjusted_miss']=control.adjusted4_dB.abs()>3
    control['tip_over3']=control.tip4_shift_dB.abs()>3
    control['gained']=control.miss&~control.adjusted_miss
    control['lost']=control.adjusted_miss&~control.miss
    control.groupby(['GHz','pol','depth_from_dB']).agg(samples=('miss','size'),nominal_misses=('miss','sum'),
            adjusted_misses=('adjusted_miss','sum'),tip_shift_over3=('tip_over3','sum'),
            gained=('gained','sum'),lost=('lost','sum')).reset_index().to_csv(HERE/'tip_depth.csv',index=False)
    for f in (3,5):
        a=df[(df['shape']=='one')&(df.GHz==f)]
        print('Matched tip',f,(a.sheet_abs_dB>3).sum(),(a.adjusted4_dB.abs()>3).sum(),
              a.tip4_shift_dB.abs().max(),a.tip3_shift_dB.abs().max())


if __name__=='__main__':main()
