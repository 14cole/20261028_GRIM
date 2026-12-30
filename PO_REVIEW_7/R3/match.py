"""Match split decisions at all depths by the initial footprint and current center."""
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent
v=pd.read_csv(HERE/'rays.csv.gz')
a=pd.read_csv(HERE/'footprints.csv')
keys=['case','method','root','stage','halves','owner','target']
joined=[]
for (case,method),both in v.groupby(['case','method']):
    base=both[both['transform']=='base'].reset_index(drop=True)
    mirror=both[both['transform']=='mirror'].reset_index(drop=True)
    features=keys[2:]+['x','y','z','hit_x','hit_y','hit_z']
    dist,q=cKDTree(mirror[features].to_numpy()).query(base[features].to_numpy())
    use=dist<1e-9
    assert len(np.unique(q[use]))==sum(use)
    left=base[use].reset_index(drop=True)
    right=mirror.iloc[q[use]].reset_index(drop=True)
    assert (left[keys]==right[keys]).all().all()
    pairs=left[keys].copy()
    pairs['gap_m']=dist[use]
    for sample,tag in [(left,'base'),(right,'mirror')]:
        for col in ['piece','piece_row','bend_u','bend_v','bend_w','bend_limit','fan_u','fan_v','fan_w','split']:
            pairs[col+'_'+tag]=sample[col]
    pairs[['x','y','z','hit_x','hit_y','hit_z']]=left[['x','y','z','hit_x','hit_y','hit_z']]
    joined.append(pairs)
z=pd.concat(joined,ignore_index=True)
z['different']=z.split_base!=z.split_mirror
k=2*np.pi*5e9/299792458.
z['bend_change']=((z.bend_limit_base>=k)!=(z.bend_limit_mirror>=k))
for tag in ['base','mirror']:
    z['fan_'+tag]=z[['fan_u_'+tag,'fan_v_'+tag]].max(axis=1)
z['fan_change']=(z.fan_base>.5)!=(z.fan_mirror>.5)
assert (z.bend_change|z.fan_change|~z.different).all()
table=z.groupby(['case','method','stage','halves']).agg(n=('root','size'),different=('different','sum'),max_gap_m=('gap_m','max')).reset_index()
table.to_csv(HERE/'decisions.csv',index=False)
print(table.to_string(index=False))
z=z[z.different].merge(a[['case','method','root','VV_shift_m','HH_shift_m']],on=['case','method','root'],how='left').fillna(0)
z.to_csv(HERE/'different_splits.csv',index=False)
print(z.groupby(['case','method'])[['bend_change','fan_change']].sum())
print(z.groupby('case').head(1).T.to_string())
