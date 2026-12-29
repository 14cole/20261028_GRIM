"""Add independent MG and harmonic-law witnesses for the T11 expansion."""
import math,cmath,json
from pathlib import Path
out=[]
for j in json.loads(Path('cases/t11.json').read_text()):
    if j['key']!='linear':continue
    x=j['x']
    cols=lambda k:[complex(v) for v in j[k]]
    mg=lambda h,p:h*(p+2*h+2*x*(p-h))/(p+2*h-x*(p-h))
    for key in ('maxwell-garnett','harmonic'):
        a,b=cols('e')
        u,v=cols('m')
        e,m=(mg(a,b),mg(u,v)) if key=='maxwell-garnett' else (1/((1-x)/a+x/b),u*(1-x)+v*x)
        z=1j*cmath.sqrt(m/e)*cmath.tan(2*math.pi*j['f']*1e9*j['t']*.0254/299792458*cmath.sqrt(m*e))
        out.append(dict(j,key=key,db=20*math.log10(abs((z-1)/(z+1)))))
Path('cases/t11extra.json').write_text(json.dumps(out,indent=1)+'\n')
