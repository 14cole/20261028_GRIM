"""Compare independent ±20% sheet, ±17% spacer at -20 dB. Integrate conditional pass probability over sheet perturbation."""
import json,numpy as np
from scipy.integrate import quad
from pathlib import Path
def conditional(x,rs):
 g=1/(rs*(1+.2*x))
 m=.1
 allowed=(m*m*(1+g)**2-(1-g)**2)/(1-m*m)
 return min(1,np.arctan(np.sqrt(max(0,allowed)))/(.17*np.pi/2))
res=[]
for rs in [1.,1.006,1.02,1.03]:
 a=quad(conditional,-1,1,args=(rs,),epsabs=1e-11,limit=400)[0]/2
 res.append([rs,a])
print(res)
Path('cases/t8rank.json').write_text(json.dumps(res))
