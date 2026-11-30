"""Recompute field errors, reference uncertainty and all public decisions from saved records."""
from pathlib import Path
from itertools import combinations
import json,numpy as np
root=Path(__file__).resolve().parent
def read_arrays(path):
 with np.load(path,allow_pickle=False) as v:
  assert np.array_equal(v['angles'],np.arange(0,360,2.));return {p:v[p] for p in ('TE','TM')}
def distance(x,y):return {p:float(max(abs(x[p]-y[p]))/max(abs(y[p]))) for p in y}
rows=[];refs={};u={}
for freq in ['4.0','4.4']:
 files=['nys','nys_previous','gal','gal_previous']; refs[freq]={k:read_arrays(root/'refs'/f'{freq}_{k}.npz') for k in files}; uncertainty={p:0. for p in ('TE','TM')}
 for k,l in combinations(files,2):
  d=distance(refs[freq][k],refs[freq][l]);uncertainty={p:max(d[p],uncertainty[p]) for p in uncertainty}
 u[freq]=uncertainty
for path in sorted((root/'fields').glob('*/host.json')):
 host=json.loads(path.read_text());case=path.parent/'record.json';r=json.loads(case.read_text()) if case.exists() else {};m=r.get('metadata',{});g=m.get('mesh_convergence') or {};am=m.get('adaptive_mesh') or {};t=r.get('target');f=str(r.get('frequency_ghz')); row=dict(job=path.parent.name,mesh=r.get('fixture'),frequency_ghz=r.get('frequency_ghz'),route=r.get('route'),field_target=t,status=r.get('status','timeout' if host['timeout'] else 'error'),parent_s=host['parent_s'],peak_mib=max(host['peak_mib_sample'],r.get('peak_mib',0)),panels=m.get('panel_count'),degree=m.get('polynomial_degree'),unknowns=m.get('dense_largest_system'),condition=m.get('condition_est_max'),strategy=am.get('strategy'),max_change=g.get('complex_max_normalized'),refusal=r.get('reason'))
 if row['status']=='returned':
  raw=read_arrays(path.parent/'fields.npz'); row['errors']={k:distance(raw,v) for k,v in refs[f].items()}; row['upper_envelope']=max(row['errors']['nys'][p]+u[f][p] for p in ['TE','TM']);row['qualified_at_field_target']=row['upper_envelope']<=t;assert max(u[f].values())<0.2*t
 rows.append(row)
print(json.dumps({'reference_diameters':u,'jobs':rows},indent=1))
