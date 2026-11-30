"""Own coated kite with an offset, dissimilar triangular PEC core. Output baseline and graded .geo."""
from pathlib import Path
import numpy as np
out=Path(__file__).resolve().parent/'own-fixtures';out.mkdir(exist_ok=True)
outer=np.array([[-.063,.001],[-.017,.039],[.053,.023],[.049,-.018],[-.013,-.034]])
inner=np.array([[-.034,.001],[.013,.017],[.028,-.008],[-.006,-.016]])
for L in [0,2,4]:
 txt=[f'Title: offset clipped kite L{L}']
 for c,t in [(outer,3),(inner,4)]:
  txt+=['Segment: '+str(t),f'properties: {t} 0 0 1 0']
  for x,y in zip(c,np.roll(c,-1,axis=0)):
   h=min(.2,.0125/np.linalg.norm(y-x))
   points=np.array(sorted(set([0,1]+[h*.45**j for j in range(L)]+[1-h*.45**j for j in range(L)])))
   z=x+(y-x)*points[:,None];z[0]=x;z[-1]=y
   txt+=[' '.join(f'{v:.17g}' for v in [*z1,*z2]) for z1,z2 in zip(z,z[1:])]
 (out/f'kite-L{L}.geo').write_text('\n'.join(txt+['IBCS_Resistances:','','Dielectrics:','1 3.15 -0.085 1.09 -0.025','']))
