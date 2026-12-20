"""Field-level angle subsampling and paired cost accounting. Only reads existing records."""
import numpy as np
from analyze import ROOT,read,save
import json
def angle_sensitivity():
    for folder in sorted([*(ROOT/'data').iterdir(),*(ROOT/'transfer').iterdir()]):
        if not (folder/'comparisons.csv').exists(): continue
        raw=folder/'raw'
        full=np.load(raw/(folder.name+'-lu.npy'),allow_pickle=False)
        for r in read(folder/'comparisons.csv'):
            a=np.load(raw/(r['tag']+'.npy'),allow_pickle=False)
            err=abs(a-full)/np.max(abs(full),axis=0)
            for size in (4,8,12,24,36,72):
                step=360//size
                exceed=err[:360,1].reshape(size,step).max(axis=0)>1.e-10
                yield dict(tag=r['tag'],size=size,offsets=step,detected=int(sum(exceed)),full_exceeds=int((err[:,1]>1.e-10).sum()),minmax=float(err[:360,1].reshape(size,step).max(axis=0).min()))
def cost():
    controls={x['tag'][-2:]:x for x in read(ROOT/'data'/'initial'/'comparisons.csv')}
    for folder in sorted([*(ROOT/'data').iterdir(),*(ROOT/'transfer').iterdir()]):
        if not (folder/'comparisons.csv').exists():continue
        details={r['tag']:r for r in read(folder/'details.csv')}
        for r in read(folder/'comparisons.csv'):
            tag=r['tag']; detail=details[tag]
            meta=json.loads((folder/'raw'/(tag+'.json')).read_text())
            assert meta['fit']==['weighted','weighted']
            if folder.parent.name=='transfer':
                ref=next(x for x in read(folder/'comparisons.csv') if x['tag'].endswith('-f43'))
            else:ref=controls[str(meta['options']['fitseed'])]
            row={k:r[k] for k in 'tag gate strict_ok cond requests storage_MiB rss_MiB cpu_s seconds rank irank vv hh physical scaled db phase min_amp below field_miss num_miss'.split()}
            for key in ['requests','storage_MiB','rss_MiB','cpu_s','seconds']:
                row[key+'_pct']=100*(float(r[key])/float(ref[key])-1)
            row.update({k:detail[k] for k in ['assembly_s','factor_s','VV_above_target','HH_above_target','HH_max_angle','HH_ret_e','HH_op_e']})
            row['active_scales']=' '.join(str(v) for v in meta['calibration'][0]['scale'])
            row['operator_ranks']=' '.join(str(v['max_rank']) for v in meta['operators'])
            yield row
if __name__=='__main__':
    save(ROOT/'angle_probes.csv',list(angle_sensitivity()))
    save(ROOT/'paired.csv',list(cost()))
