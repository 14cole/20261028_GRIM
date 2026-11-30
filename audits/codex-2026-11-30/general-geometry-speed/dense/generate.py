"""Two unrelated smooth, non-mirrored outlines used in complete-job timing."""
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent/'inputs'
for name,n,props,material in [('smoothpec',280,'2 1 0 0 0',''),('smoothdiel',210,'3 1 0 1 0','1 3.15 -0.1 1.1 -0.02')]:
    t=np.arange(n+1)*-2*np.pi/n
    if name=='smoothpec':
        r=.060*(1+.14*np.cos(3*t+.77)+.06*np.sin(5*t))
        x=r*np.cos(t)+.004*np.sin(2*t+.7);y=.72*r*np.sin(t)
    else:
        r=.052*(1+.17*np.cos(2*t+.22)+.12*np.sin(3*t+1.9))
        x=.77*r*np.cos(t)+.004*np.cos(4*t);y=r*np.sin(t)
    z=np.array([x,y]).T;z[-1]=z[0]
    lines=['Title: '+name,'Segment: boundary','properties: '+props]
    lines.extend(' '.join(format(num,'.17g') for num in (*a,*b)) for a,b in zip(z[:-1],z[1:]))
    lines+=['IBCS_Resistances:','','Dielectrics:',material]
    (root/(name+'.geo')).write_text('\n'.join(lines)+'\n')
