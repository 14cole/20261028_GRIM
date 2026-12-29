"""Mixtures and tabular-layer witnesses, independent quarter-wave transform."""
import numpy as np,json
from pathlib import Path
cases=[]
c=299792458
for f in (5.71,10.45,16.11):
    x=.37
    e=(2.8-.047j,14.41-4.1j)
    m=(1.01-.03j,3.2-1.1j)
    for key,fn in dict(log=lambda a,b:a**(1-x)*b**x,looyenga=lambda a,b:((1-x)*a**(1/3)+x*b**(1/3))**3,linear=lambda a,b:a*(1-x)+b*x).items():
        eps,mu=fn(*e),fn(*m)
        for t in (.045,.126,.298):
            z=1j*np.sqrt(mu/eps)*np.tan(2*np.pi*f*1e9*t*.0254/c*np.sqrt(eps*mu))
            cases.append(dict(f=f,x=x,key=key,e=list(map(str,e)),m=list(map(str,m)),t=t,db=20*np.log10(abs((z-1)/(z+1)))))
Path('cases/t11.json').write_text(json.dumps(cases,indent=1)+'\n')
