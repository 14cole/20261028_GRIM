"""Read-only comparison of two current GRIM PO complex response files. No resampling."""
import argparse,hashlib,csv,json
from pathlib import Path
import numpy as np
def require(ok,msg):
 if not ok:raise ValueError(msg)
def digest(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p,mesh=None):
 with np.load(p,allow_pickle=False) as g:
  raw=g['rcs_complex']
  axes=[g[k] for k in ['azimuths','elevations','frequencies','polarizations']]
  meta=json.loads(str(g['component_provenance_json']))
  units=json.loads(str(g['units']))
  require(meta.get('schema')=='ghost.assembly.mesh-estimate.v1','Expected a current PO solver record')
  require(str(g['storage_kind'])=='complex' and str(g['storage_domain'])=='raw_field' and
   str(g['complex_field_domain'])=='coherent_radar_frame_far_field_amplitude','Expected coherent radar amplitudes')
  require([units[k] for k in ['azimuth','elevation','frequency','rcs_log_unit']]==['deg','deg','GHz','dBsm'],'Units mismatch')
  require(str(g['assembly_angular_coordinate_contract'])=='ghost.radar-azimuth-elevation.coming-from.deg.v1' and str(g['polarization_basis'])=='earth V/H' and meta['nose_azimuth_deg']==90,'Coordinate or polarization mismatch')
  require(all(q.ndim==1 and len(q)>0 and len(np.unique(q))==len(q) for q in axes),'Empty or duplicate grid')
  require(all(np.isfinite(q).all() for q in axes[:3]) and np.min(axes[2])>0,'Invalid sampling grid')
  require(set(axes[3])=={'VV','HH','VH'} and tuple(map(len,axes))==raw.shape and np.iscomplexobj(raw) and np.isfinite(raw).all(),'Unexpected shape, channels or field data')
  if mesh is not None:require(digest(mesh)==meta['mesh_sha256'],'Supplied mesh digest differs from run record')
  mode=(bool(meta.get('round_body')),('all' if meta.get('all_bounces') else int(meta['bounces'])),bool(meta['flip_normals']),meta['sharp_edge_deg'],meta['crease_deg'])
  summary={'sha256':digest(p),'mesh_sha256':meta['mesh_sha256'],'mesh_supplied':mesh is not None,'mesh_units':meta['mesh_units'],'solver':mode,'coating_sha256':meta.get('coating_sha256'),'coated_area_sha256':meta.get('coated_area_sha256'),'blocks':[b.get('coating_sha256') for b in meta.get('blocks',[])],'size':raw.size}
  values=10*np.log10(4*np.pi*np.abs(raw)**2+1e-100)
  look={}
  for i,j,k,l in np.ndindex(raw.shape):
   key=(float(axes[2][k]),float(axes[0][i]),float(axes[1][j]),str(axes[3][l]))
   look[key]=float(values[i,j,k,l])
  return look,summary
def compare(files,meshes=None):
 require(len(files) in (2,4),'Use one pair or two pairs')
 runs=[load(p,None if not meshes else meshes[i%2]) for i,p in enumerate(files)]
 levels=[r[0] for r in runs];info=[r[1] for r in runs]
 for i in range(0,len(files),2):
  require(info[i]['solver']==info[i+1]['solver'],'PO mode, reflection policy, normal settings or edge criteria differ within a pair')
 if len(files)==4:
  for a,b in [(0,2),(1,3)]:
   require(all(info[a][key]==info[b][key] for key in ['mesh_sha256','mesh_units','coating_sha256','coated_area_sha256','blocks']),'The check pair must reproduce the two input models and materials')
 peak=max(max(v.values()) for v in levels)
 allkeys=sorted(set.union(*(set(v) for v in levels)))
 rows=[];num=0;product=0
 for key in allkeys:
  a,b=[v.get(key) for v in levels[:2]]
  delta=None if None in (a,b) else b-a
  if delta is not None:num+=1
  depth=lambda x:None if x is None else peak-x
  c,d=[v.get(key) for v in levels[2:]] if len(files)==4 else (None,None)
  check=None if None in (c,d) else d-c
  status='missing primary sample' if delta is None else 'unpaired check' if check is None else 'opposite sign' if delta*check<0 else 'same sign' if delta*check>0 else 'zero in a pair'
  if check is not None and delta is not None:product+=1
  rows.append([*key,a,b,delta,depth(a),depth(b),None if delta is None else int(abs(delta)>3),c,d,check,depth(c),depth(d),None if check is None or delta is None else check-delta,status])
 return rows,{'runs':info,'peak_dBsm':peak,'union_rows':len(rows),'paired_rows':num,'two_pairs':product}
def publish(rows,info,folder):
 root=Path(folder);root.mkdir(exist_ok=False)
 with (root/'comparison.csv').open('x') as f:
  w=csv.writer(f);w.writerow('GHz az el pol A_dBsm B_dBsm B_minus_A_dB downA downB abs_change_gt3 check_A check_B check_delta down_check_A down_check_B check_minus_primary_dB sign'.split());w.writerows(rows)
 (root/'inputs.json').write_text(json.dumps(info,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('A');p.add_argument('B');p.add_argument('--check',nargs=2,metavar=('A2','B2'));p.add_argument('--meshes',nargs=2,metavar=('MESH_A','MESH_B'));p.add_argument('--out',required=True)
 a=p.parse_args()
 rows,info=compare([a.A,a.B]+(a.check or []),a.meshes)
 publish(rows,info,a.out)
 print(info['paired_rows'],'shared samples of',info['union_rows'])
