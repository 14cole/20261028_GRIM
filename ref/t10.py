import numpy as np,skrf as rf,json
from pathlib import Path
d=Path('cases/t10')
d.mkdir(exist_ok=True)
f=np.linspace(2.11,5.78,7)
a=np.exp(-.18j*f)
s=np.array([[.08*a,.42*a*a],[.6*a**3,.15*a**4]]).transpose(2,0,1)
n=rf.Network(frequency=rf.Frequency.from_f(f,unit='GHz'),s=s,z0=50)
answer={}
for unit in ['hz','khz','mhz','ghz']:
 for form in ['ri','ma','db']:
  n.frequency.unit=unit
  name=unit+form
  n.write_touchstone(str(d/name),form=form)
  path=d/(name+'.s2p')
  # remove version string and comments
  rows=[r for r in path.read_text().splitlines() if not r.startswith('!')]
  path.write_text('\n'.join(rows)+'\n')
  v=rf.Network(str(path))
  assert np.allclose(v.s,s) and np.allclose(v.f,f*1e9)
  answer[name]=[f.tolist(),list(map(str,s[:,0,0])),list(map(str,s[:,1,0]))]
for tag,body in {'trunc':rows[:-1]+[rows[-1].rsplit(None,2)[0]],'dup':rows+rows[-1:],'order':rows[:-2]+rows[-2:][::-1]}.items():
 (d/(tag+'.s2p')).write_text('\n'.join(body)+'\n')
 answer[tag]='reject or warn, sorting OK if aligned'
json.dump(answer,open('cases/t10.json','w'),indent=1)
