"""Independent million draws. Air-spaced resistive sheet at quarter wave, PEC backing."""
import numpy as np,json
from scipy.special import ndtr,ndtri
z=376.730313668
n=10**6
rng=np.random.default_rng(954612)
out=[]
for group in [0.,1.,-.6]:
 for law in ['uniform','normal']:
  a,b=rng.standard_normal((2,n))
  y=group*a+(1-group**2)**.5*b
  def trans(x):
   p=ndtr(x)
   return 2*p-1 if law=='uniform' else ndtri(ndtr(-3)+p*(ndtr(3)-ndtr(-3)))/3
  u,v=trans(a),trans(y)
  g=1/(1+.2*u)-1j/np.tan(np.pi/2*(1+.17*v))
  db=20*np.log10(abs((1-g)/(1+g)))
  out.append(dict(group=group,law=law,pearson=float(np.corrcoef(u,v)[0,1]),predicted_uniform=float(6/np.pi*np.arcsin(group/2)),fractions={str(d):float(np.mean(db>d)) for d in (-20,-16,-15,-14.5)}))
  if law=='uniform': assert abs(out[-1]['pearson']-out[-1]['predicted_uniform'])<.003
json.dump(dict(f=9.37,sheet=z,t=.299792458/9.37/4/.0254,sheet_pct=20,t_pct=17,runs=out,rare='sheet only, uniform +/-20%, fail iff R < .8004 eta. true p=.001, expected zero failures in .999^N runs',rare_db=20*np.log10((1-.8004)/(1+.8004))),open('cases/t8.json','w'),indent=1)
