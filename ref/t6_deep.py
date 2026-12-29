"""Alternate thicknesses with the same complex tensors, independent closed form."""
import json,numpy as np
from pathlib import Path
D=json.loads(Path('cases/t6.json').read_text())
f=np.array(D['f'])
out={}
for d in (.19,.255,.33):
    out[d]=[]
    for row in D['samples']:
        e=complex(D['e'])*np.trace(row['eps_multiplier'])/3
        m=complex(D['m'])*np.trace(row['mu_multiplier'])/3
        z=np.sqrt(m/e)
        r=(z-1)/(z+1)
        p=np.exp(-4j*np.pi*f*1e9*np.sqrt(e*m)*d*.0254/299792458)
        g=(r-p)/(1-r*p)
        out[d].append((20*np.log10(abs(g))).tolist())
Path('cases/t6_deep.json').write_text(json.dumps(out,indent=1))
