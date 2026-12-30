"""Single pair versus three smooth controls, plus a fixed-remainder diagnostic."""
import sys
import numpy as np
import pandas as pd
from field import HERE,R12
sys.path.insert(0,str(R12/'R2'))
import analyze as a
BASE=R12.parent
def smooth():
    r=BASE/'PO_REVIEW_11'
    c,e=[np.load(r/f'R2/{f}fie_10_12.npz') for f in ['c','e']]
    m=np.load(r/'R1/rim12.npz')
    def repeat(x):return np.tile(x,(72,1,1))
    pair=np.stack([repeat(x['increments'][6]) for x in [c,e]]+[repeat(m['modes'][6])])
    body=np.stack([c['amp'],e['amp'],repeat(m['amp'])])
    return pair,body

def run(draw):
    audit=pd.read_csv(HERE/'audit.csv')
    assert len(audit)==8 and audit.relative.max()<2.e-11 and audit.symmetry.max()<2.e-11
    pairs,totals=smooth()
    full=np.load(R12/'R9/346.npz')
    base=np.load(R12/'R3/frozen56.npz')
    rest=full['bare']-a.tiles(full['orders'][6])
    tags=[];data=[];time=[]
    for n in range(2,6):
        f=np.load(HERE/f'p{n}46_10000.npz')
        p=f['amp']
        assert p.shape==(72,3,2) and np.all(np.isfinite(p))
        np.testing.assert_array_equal(f['order'],[n,4,6])
        np.testing.assert_array_equal(p,a.tiles(p[:18]))
        assert f['MHz']==10000 and f['diag'][1]<1.e-9 and f['sym']<1.e-11
        delta=np.nan
        if n in (2,3):
            old=base if n==2 else full
            delta=abs(a.tiles(old['orders'][6])-p).max()
            assert delta<3.e-11
            np.testing.assert_allclose(f['diag'][0],old['diag'][6,0],rtol=1.e-7)
        tags.append('Q'+str(n)+'46')
        data.append(dict(pair=p,diagnostic=rest+p))
        time.append(dict(rule=tags[-1],condition=f['diag'][0],residual=f['diag'][1],symmetry=f['sym'].item(),
            replay_m=delta,cpu_s=f['cpu'].item(),wall_s=f['elapsed'].item(),MiB=f['MiB'].item()))
    np.testing.assert_allclose(data[1]['diagnostic'],full['bare'],atol=3.e-11,rtol=0)
    seq=[];steps=[];rows=[];bins=[]
    for k,ref in [('pair',pairs),('diagnostic',totals)]:
        r=ref[0]
        depth=a.db(r).max(axis=(0,1))-a.db(r)
        for j,(tag,point) in enumerate(zip(tags,data)):
            u=point[k]
            d=a.table([tag,'smooth'],[point,{k:r}],k).rename(columns={tag+suffix:'test'+suffix
                  for suffix in ['_real_m','_imag_m','_dBsm','_dB','_mm','_phase_deg']})
            d=d.drop(columns=['last_range_dB','last_max_phase_deg','last_max_rel','all_range_dB'])
            d['rule']=tag
            d['depth_dB']=depth.ravel()
            d['depth_bin']=10*(d.depth_dB//10)
            d['range_dB']=np.ptp(a.db(ref),0).ravel()
            d['electric_dBsm']=a.db(ref[1]).ravel()
            d['magnetic_dBsm']=a.db(ref[2]).ravel()
            d['miss']=abs(d.test_dB)>3
            seq.append(d)
            for name,q in [('all',d),('oblique',d[d.el_deg!=0]),('broadside',d[d.el_deg==0])]:
                rows.append(dict(field=k,region=name,rule=tag,n=len(q),miss=q.miss.sum(),max_dB=q.test_dB.abs().max(),
                    max_deg=q.test_phase_deg.abs().max(),rms_mm=np.sqrt(np.mean(q.test_mm**2)),range_dB=q.range_dB.max()))
            for g,q in d.groupby('depth_bin'):
                bins.append(dict(field=k,rule=tag,depth_bin=g,n=len(q),over3=q.miss.sum(),over_half=(abs(q.test_dB)>.5).sum()))
            if j:
                b=data[j-1][k]
                e=abs(a.db(b)-a.db(r));v=abs(a.db(u)-a.db(r))
                steps.append(dict(field=k,first=tags[j-1],second=tag,max_mm=abs(u-b).max()*1000,
                    max_dB=abs(a.db(u)-a.db(b)).max(),max_phase_deg=abs(a.phase(u,b)).max(),
                    lost=((e<=3)&(v>3)).sum(),gained=((e>3)&(v<=3)).sum(),worse=(v>e).sum()))
        if draw:
            a.plot(HERE/(k+'.png'),tags+['Smooth'],data+[{k:r}],k,'Order ±6' if k=='pair' else 'Rest fixed at Q346')
    levels=pd.concat(seq,ignore_index=True)
    for fn,t in [('levels.csv.gz',levels),('cuts.csv',levels[levels.az_deg==0].reset_index(drop=True)),
            ('timing.csv',pd.DataFrame(time)),('depth.csv',pd.DataFrame(bins)),
            ('steps.csv',pd.DataFrame(steps)),('summary.csv',pd.DataFrame(rows))]:
        a.saved(HERE,fn,t,draw)
    print('Verified two geometry audits, two full-mesh replays and 3,456 levels.')
if __name__=='__main__':run('generate' in sys.argv[1:])
