"""Generate a review map from raw runs. Use the two finest available meshes per pair."""
import numpy as np,csv,json
from pathlib import Path
from itertools import groupby
from t1 import c
D=json.load(open('cases/t1.json'))
g={}
for path in Path('out').glob('t1_*_*_*_*_*.txt'):
 _,shape,name,p,mode,N=path.stem.split('_')
 if shape=="fins" and name in ("matched","invisible") and "--all" not in __import__("sys").argv: continue
 g.setdefault((shape,name,p),{}).setdefault(int(N),{})[mode]=np.loadtxt(path)
html=['''<!doctype html><meta charset="utf-8"><title>FREDDY • 9.37 GHz</title>
<style>body{font:15px system-ui;max-width:1240px;margin:32px;color:#142738}table{border-collapse:collapse}td,th{padding:4px 10px;text-align:left}div{height:23px;width:900px}small{font-size:13px}</style><h2>Monostatic width · 9.37 GHz</h2>
<p>Colour shows the IBC result minus the explicit coating in dB. Each column is one degree, from +x towards +y. Hover for values. E and H name the axial field.</p>
<p><b style="color:#c44429">■ Above +3 dB</b> &nbsp; <b style="color:#2262ac">■ Below −3 dB</b> &nbsp; <b style="color:#418275">■ Within 3 dB</b> &nbsp; ■ Grey indicates mesh or threshold uncertainty.</p>
<output style="position:sticky;top:0;background:white;padding:4px" id="out">Move across a row to read it.</output><table><tr><th>Body</th><th>Coat</th><th>Axis</th><th><div style="display:flex;justify-content:space-between">'''+''.join(f'<span>{i}°</span>' for i in range(0,361,30))+'</div></th><th>Over</th></tr>']
with open('out/angles.csv','w') as csvfile:
 w=csv.writer(csvfile); w.writerow('body,coat,axis,deg,mesh1,mesh2,ibc_dB,layer_dB,delta_dB,ibc_step,layer_step,max_relative_field_step,class'.split(','))
 for (shape,name,p),z in sorted(g.items()):
  meshes=sorted([n for n in z if len(z[n])==2])
  if len(meshes)<2:continue
  l,h=meshes[-2:]
  a,b=[z[h][x][:,0] for x in ('local','layer')]
  err=np.array([abs(z[h][x][:,0]-z[l][x][:,0]) for x in ('local','layer')])
  ferr=np.maximum.reduce([np.linalg.norm(z[h][x][:,1:]-z[l][x][:,1:],axis=1)/np.linalg.norm(z[h][x][:,1:],axis=1) for x in ('local','layer')])
  d=a-b
  # Empirical stability filter only, not a bound on continuum error.
  ok=(err.max(0)<.25)&(ferr<.05)&(np.abs(np.abs(d)-3)>err.sum(0))
  cl=np.where(ok,np.where(d>3,'high',np.where(d< -3,'low','in')),'?')
  n=np.sum(ok&(abs(d)>3))
  j=np.argmax(np.where(ok,abs(d),-1))
  mirror=np.max(abs(d-d[(-np.arange(360))%360]))
  print(shape,name,p,l,h,'stable',sum(ok),'over',n,'peak at',j,'%.4f %.4f %.4f'% (a[j],b[j],d[j]),'mirror %.5g'%mirror)
  cols=[];titles=[]
  for i in range(360):
   w.writerow([shape,name,p,i,l,h,a[i],b[i],d[i],*err[:,i],ferr[i],cl[i]])
   color={'?':'#bdc4ca','high':'#c44429','low':'#2262ac','in':'#95c8ba'}[cl[i]]
   cols.append(f'{color} {i/3.6}% {(i+1)/3.6}%')
   titles.append(f'{shape} {name} {p} · {i}° · IBC {a[i]:.3f} dB · layer {b[i]:.3f} dB · difference {d[i]:+.3f} dB · {cl[i]}')
  html.append(f'<tr><td>{shape}</td><td>{name}</td><td>{p}</td><td><div style="background:linear-gradient(to right,{",".join(cols)})" data-t=\'{json.dumps(titles)}\' onmousemove="document.querySelector(\'#out\').textContent=JSON.parse(this.dataset.t)[Math.floor(event.offsetX*.4)]"></div></td><td>{n}</td></tr>')
Path('out/angles.html').write_text(''.join(html)+'</table><small>Numbers for cylinders are outer radius in wavelengths. Width relative to one free-space wavelength. Grey if either mesh step ≥0.25 dB or ≥5% complex field, or distance from threshold ≤ sum of absolute dB steps. This is an empirical screen. See angles.csv for every value.</small>')
