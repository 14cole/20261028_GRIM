import sys, json, numpy as np
from pathlib import Path
from array import array
from t1 import c
from ibc import design_search as ds, material_dispersion as md, io, search_checkpoint as check
from ibc import s_parameters as sp
x=json.load(open('cases/open.json'))
e=complex(*x['e'])
def pair(n,seed,refine=False,start=.5):
 comps=[dict(file=str(i),parts=y,density=1.) for i,y in enumerate([start,1-start])]
 req=ds.MixSearchRequest(c.UncertaintyConfig(False,0,0,0),comps,[x['f']],c.normalize_mix_rule('linear'),False,True,None,x['d'],dict(angles=[0],wave_pol='te',metric_key='metal_loss_db',target=-20,direction='at_most',unit='dB'),'nominal',seed,[0,0],[1,1],n,1,refine)
 out=ds.run_mix_search(req,read_table=lambda i:c.MaterialTable([1.,20.],[(e,1.5)[int(str(i))]]*2,[1.]*2))
 y=out[0][0]
 return y.fractions[0],y.score_db-20
if __name__=='__main__':
 for n in [1,2,3,4,6,8,10,16,20,400]:
  print('range',n,pair(n,1301))
 # Interior optimum at x=.75 instead of 1, so a replacement draw can improve it
 e=1.5+(e-1.5)/.75
 for n in [4,6,8,10,16,20,400]:
  cases=[(*pair(n,seed),seed) for seed in range(1301,1325)]
  print('random',n,len(set(cases_[:2] for cases_ in cases)),min(cases,key=lambda r:r[1]),max(cases,key=lambda r:r[1]))
 for seed in [1301,1311]:
  print('with refinement',seed,pair(4,seed,True))
 data=np.load('cases/open.npz')
 for values in data['medium']:
  result=md.check_causality(data['f'],values)
  print('causal',result.verdict,result.rms,result.bend)
 sample=sp.extract(sp.read_s_parameters('cases/t7/dip.s2p'),sp.SampleSetup(.0031))
 print('gain save',sample.table()[1])
 root=Path('out/open')
 root.mkdir(exist_ok=True)
 for name,rows in dict(original=['9,3,-1,1,0','10,4,-1,1,0'],reversed=['10,4,-1,1,0','9,3,-1,1,0'],dup=['9,3,-1,1,0','9,4,-1,1,0'],bad=['9,3,-1,1,0','10,4,-1,1'],nan=['9,3,-1,1,0','10,4,nan,1,0']).items():
  p=root/(name+'.csv')
  p.write_text('\ufeffFrequency (GHz),EPS REAL,EPS IMAG,MU REAL,MU IMAG\n'+'\n'.join(rows))
  try:print(name,io.read_material_table(p))
  except Exception as exc:print(name,exc)
 for tag,save,read,arg in [('project',io.save_project_file,io.load_project_file,dict(layers=[])),('fsearch',check.save_checkpoint,check.load_checkpoint,dict(identity='a'*64,next_index=2,total=4,plots_complete=False,score_rows=array('d',range(10))))]:
  p=root/('trial.'+tag)
  save(p,arg)
  buf=p.read_bytes()
  print(tag,'roundtrip',read(p)==arg)
  def reject(b):
   p.write_bytes(b)
   try:read(p)
   except Exception as exc:return type(exc).__name__
   return 'accepted'
  print('truncations',[reject(buf[:j]) for j in [0,1,len(buf)//2,len(buf)-4]])
  if tag=='fsearch':
   pos=buf.index(array('d',range(10)).tobytes())
   print('corrupt score',reject(buf[:pos]+bytes([buf[pos]^1])+buf[pos+1:]))
