"""Closed form in the equal-constituent limit, independent of volume and shape."""
import json,cmath,math
from pathlib import Path
e,m=2.1-.31j,1-.12j
f=10.
d=.108
eta=cmath.sqrt(m/e)
rho=(eta-1)/(eta+1)
p=cmath.exp(-4j*math.pi*f*1e9*.0254*d*cmath.sqrt(m*e)/299792458)
g=(rho-p)/(1-rho*p)
Path('cases/t6_limit.json').write_text(json.dumps({'contrast':1,'kind':'sphere','fraction':.318,'f':f,'gamma':str(g),'db':20*math.log10(abs(g))}))
