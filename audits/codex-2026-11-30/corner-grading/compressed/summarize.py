"""Recompute field, resource and hierarchy comparisons from production exports."""
from pathlib import Path
from statistics import median
import hashlib,json
import numpy as np

root=Path(__file__).resolve().parent
raw=root/'raw'
def error(a,b):
    assert a.shape==b.shape==(180,2)
    return dict(zip(('TE','TM'),map(float,np.max(abs(a-b),axis=0)/np.max(abs(b),axis=0))))
def read(folder):
    with np.load(folder/'fields.grim',allow_pickle=False) as f:
        assert np.array_equal(f['azimuths'],np.arange(0,360,2.)) and f['frequencies'].tolist()==[4.]
        result=[]
        for channel in ('VV','HH'):
            i=f['polarizations'].tolist().index(channel)
            result.append(f['rcs_complex'][:,0,0,i])
        fields=np.stack(result,axis=1)
    assert np.isfinite(fields).all()
    return fields
ref=read(raw/'ref88-dense-p3-1')
refs={f'ref{n}':read(raw/f'ref{n}-dense-p3-1') for n in (40,64,88)}
groups={};hier={};dims={};failures={}
all_fields={}
balanced={}
larger_times={}
for d in sorted(raw.iterdir()):
    if not (d/'record.json').exists():continue
    r=json.loads((d/'record.json').read_text())
    if not r['success']:
        failures[d.name]=r.get('msg');continue
    m=r['meta'];fields=read(d);f=r['fixture'];route=r['route'];key=f'{f}/{route}'
    assert hashlib.sha256((root/'fixtures'/(f+'.geo')).read_bytes()).hexdigest()==r['sha256']
    group=groups.setdefault(key,{'time':[],'rss_mib':[],'errors':error(fields,ref),'n':r['n'],'panels':r['panels'],'condition':m['condition_est_max'],'largest_repeat_field_difference':0.})
    all_fields.setdefault(key,fields)
    group['largest_repeat_field_difference']=max(group['largest_repeat_field_difference'],max(error(fields,all_fields[key]).values()))
    if not r['diagnostic']:
        group['time'].append(r['seconds']);group['rss_mib'].append(r['rss_mib'])
        if (f in ('uniform_match','quarter') and r['rep'] in (3,4)) or f.startswith('larger_'):
            bucket=larger_times if f.startswith('larger_') else balanced
            entry=bucket.setdefault(f,{'wall':[],'cpu':[],'rss_mib':[]})
            entry['wall'].append(r['seconds']);entry['cpu'].append(r['cpu_seconds']);entry['rss_mib'].append(r['rss_mib'])
    if r['trees']:
        for t in r['trees']:
            assert t['far']['entries']+t['near']['entries']==r['n']**2
        assert all(t==r['trees'][0] for t in r['trees'])
        dims[f]=r['trees'][0]
    if route!='compressed' or f in hier:continue
    lh=[]
    for fac in m['compressed_factors']:
        h=fac['compressed'];assert h['operator']=='hmatrix'
        near_f=h['near_coefficients']/float(r['n'])**2
        op={k:h[k] for k in ('unknowns','leaf','eta','near_coefficients','max_rank','mean_rank','geometry_queries','coefficient_fraction','near_rows','interaction_lists','dense_interaction_lists','sampled_row_error','near_bytes','far_bytes','retained_bytes')}
        op.update(admissible_fraction=1-near_f,operator_mib=h['retained_bytes']/2**20,inverse_stage_mib=[pc['bytes']/2**20 for pc in fac['preconditioners']],inverse_actual_ranks=[pc['max_rank'] for pc in fac['preconditioners']],upgrade=fac.get('preconditioner_upgrade',{}).get('trigger'),gmres=fac['gmres_columns'],fallbacks=sum(pc['dense_fallbacks'] for pc in fac['preconditioners']),inverse_rank=max(pc['max_inverse_rank'] for pc in fac['preconditioners']))
        lh.append(op)
    hier[f]=dict(zip(('TE','TM'),lh))
for grp in groups.values():
    grp.update(median_seconds=median(grp['time']),median_peak_mib=median(grp['rss_mib']))
for f,t in dims.items():
    assert t['near']['entries']==hier[f]['TE']['near_coefficients']
result=dict(runs=groups,hierarchies=hier,tree_blocks=dims,failures=failures,interleaved=balanced,larger_timing=larger_times,
  reference_convergence={n:error(v,ref) for n,v in refs.items()},
  previous_reference_change=error(refs['ref40'],refs['ref64']),
  same_mesh_dense_vs_compressed={f:error(all_fields[f'{f}/compressed'],all_fields[f'{f}/dense']) for f in ('uniform','quarter')})
(root/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
for k,row in groups.items():
    print(k,row['n'],round(row['median_seconds'],2),round(row['median_peak_mib'],1),row['errors'])
