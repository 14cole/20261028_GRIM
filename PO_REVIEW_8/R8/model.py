"""Capacity projection for the fixed-cut R2 mixed solver. All byte counts in decimal GB."""
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
R2=HERE.parent/'R2'
GB=1.e9
END=1470.  # 2*(733 intervals + 2 endpoints), before imposing the pole conditions
def measurements(indices):
    rows=[]
    for g in indices:
        with np.load(R2/f'fields_{g}_10_16_high.npz') as f:
            np.testing.assert_array_equal(f['mode'],[32,40])
            np.testing.assert_allclose(f['seams'],[.2159,.0381])
            assert f['meridian']==733 and f['amp'].shape==(2,72,3,2)
            rows.append(dict(g=g,actual_cpu_s=f['cpu_s'][-1],actual_wall_s=f['wall_s'][-1],
                             actual_GB=f['peak_MiB'][-1]*2**20/GB,actual_build_s=f['assembly_cpu_s'].item(),
                             actual_table_GB=f['kernel_bytes'].item()/GB))
    return pd.DataFrame(rows).set_index('g')

def weight(s):
    # Proxy for 41 mode solves, updates and 8 sector factorizations.
    return 41*(END**2*s+END*s**2)+8*s**3/3

def predict(geometry):
    # No held-out times, memory, chosen compression ranks or audit values in this fit.
    x=geometry.set_index('g').copy()
    t=x.triangles.astype(float)
    s=x.sector.astype(float)
    train=measurements([5,6])
    D=x['sector_GB']=16*s*s/GB
    P=x['coupling_GB']=16*s*END/GB
    Q=16*42*x['unique']/GB
    x['table_GB']=x.meridian_rows*Q
    def footprint(rank_rows):
        return np.maximum(10*D,rank_rows*Q+6*D+4*P)
    typical=footprint(408)
    overhead=(train.actual_GB-typical.loc[train.index]).clip(lower=0).max()
    x['allowance_GB']=overhead
    x['pred_GB']=typical+overhead
    x['stress_GB']=footprint(480)+overhead
    x['extra_copy_GB']=x.stress_GB+D
    # Live complex arrays only, excluding workspace, shell, allocator and process.
    x['arrays_GB']=np.maximum(8*D,x.table_GB+5*D)
    build=train.actual_build_s
    residual=train.actual_cpu_s-build
    rate=build/t.loc[train.index]**2
    beta=(residual[6]-residual[5])/(weight(s[6])-weight(s[5]))
    fixed=residual[5]-beta*weight(s[5])
    assert min(fixed,beta)>0
    x['build_s']=t**2*rate.mean()
    x['fixed_s']=fixed
    x['variable_s']=weight(s)*beta
    x['pred_cpu_s']=x.build_s+x.fixed_s+x.variable_s
    x['stress_cpu_s']=np.maximum(x.pred_cpu_s,rate.max()*t**2+residual[6]*(s/s[6])**3)
    return x

def validate(predicted):
    d=predicted.join(measurements([5,6,7]))
    for key in ['GB','cpu_s']:
        d[key+'_error_pct']=100*(d['pred_'+key]/d['actual_'+key]-1)
    return d.reset_index()

def budgets(d):
    rows=[]
    for ram in [32,64]:
        for use in [.8,1.]:
            limit=ram*use
            for metric in ['extra_copy_GB','stress_GB','pred_GB','arrays_GB']:
                fits=d[d[metric]<=limit]
                assert not fits.empty
                end=fits.iloc[-1]
                rows.append(dict(RAM_GB=ram,use=use,limit_GB=limit,scenario=metric,
                         last_g=int(end.g),triangles=int(end.triangles),sector=int(end.sector),
                         at_GB=end[metric],next_GB=d.loc[d.g==end.g+1,metric].sum() if end.g<d.g.max() else np.nan,
                         cpu_minutes=end.pred_cpu_s/60,stress_minutes=end.stress_cpu_s/60))
    return pd.DataFrame(rows)
