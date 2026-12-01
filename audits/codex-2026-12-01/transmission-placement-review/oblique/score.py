"""Rescore using complex arrays. Every per-polarization denominator is that reference's own peak."""
from pathlib import Path
import numpy as np,json,os,sys
root=Path(__file__).resolve().parent
claude=Path(os.environ['REBUTTAL'])/'results/b'
angles=np.arange(0.,360.,2.)
def fields(path):
 with np.load(path) as z:
  if 'angles' in z:np.testing.assert_array_equal(z['angles'],angles)
  out={p:z[p] for p in ('TE','TM')}
 assert all(x.shape==(180,) and np.isfinite(x).all() for x in out.values())
 return out
def compare(a,b):
 out={}
 for p in b:
  d=abs(a[p]-b[p]); ix=np.argmax(d); out[p]=dict(error=float(d[ix]/np.max(abs(b[p]))),angle=float(angles[ix]))
 return out
def load(n,s):return fields(root/'results'/f'{n}-{s}.npz')
def json_in(p):return json.loads(p.read_text())
res={}
for n,f,g in json_in(root/'inputs/sweep.json'):
 data={}
 for mode in ('auto','standard','fem8','fem12','fem16','reference'):
  path=root/'results'/f'{n}-{mode}.json'
  if not path.is_file():continue
  info=json_in(path);data[mode]={k:info[k] for k in ('published','panel_count','polynomial_degree','dense_largest_system','error','unknowns','mesh_triangles','wall_s','peak_MiB') if k in info}
  host=path.with_suffix('.host.json')
  if host.is_file():data[mode]['launch_to_exit_s']=json_in(host)['wall_s']
  conv=info.get('mesh_convergence')
  if conv and mode=='auto':
   data['pair']={k:conv.get(k) for k in ('passed','published_mesh','complex_max_normalized','estimated_published_complex_max_normalized','base_panel_count','fine_panel_count')}
   data['channels']={k:{j:r.get(j) for j in ('complex_max_normalized','complex_rms_normalized','passed')} for k,r in conv.get('channels',{}).items()}
 other={}
 files={mode:load(n,mode) for mode in ('auto','standard','fem8','fem12','fem16','reference') if (root/'results'/f'{n}-{mode}.npz').is_file()}
 if n in ('star','near','off'):
  for key,stem in [('archive_auto','auto_oblique_'+n+'_1e-3'),('archive_ref','ref_oblique_'+n+'_g8')]:
   path=claude/(stem+'.npz')
   if path.is_file():files[key]=fields(path)
 path=root.parent/'mode/results'/f'{n}-flux-q8d8.npz'
 if n in ('star','near') and path.is_file():files['flux']=fields(path)
 for t,r in [('auto','flux'),('reference','flux'),('fem12','flux'),('auto','fem8'),('auto','fem12'),('auto','fem16'),('auto','reference'),('standard','reference'),('fem8','fem12'),('fem12','fem16'),('fem12','reference'),('fem16','reference'),('auto','archive_auto'),('reference','archive_ref'),('auto','archive_ref')]:
  if t in files and r in files:other[t+'_vs_'+r]=compare(files[t],files[r])
 if n=='trans':
  direction=np.stack((np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))))
  phase=np.exp(2j*2*np.pi*f*1e9/299792458*(np.array([.00073,-.00113])@direction))
  for t in files:
   path=root/'results'/f'star-{t}.npz'
   if path.is_file():other[t+'_vs_phase_shifted_original']=compare(files[t],{p:v*phase for p,v in fields(path).items()})
 res[n]=dict(frequency_GHz=f,runs=data,comparisons=other)
(root/'summary.json').write_text(json.dumps(res,indent=2)+'\n')
for k,r in res.items():
 a=r['comparisons']
 print(k,{t:(round(q['TE']['error']*1e6,2),round(q['TM']['error']*1e6,2)) for t,q in a.items() if t in ('auto_vs_fem12','auto_vs_reference','fem12_vs_reference','auto_vs_archive_ref','auto_vs_phase_shifted_original')})
