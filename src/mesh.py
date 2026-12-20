"""Change only panel count. Use identical incidence and observation angles."""
from pathlib import Path
import numpy as np
import json
import model
with np.load('raw/grain736-lu.npz') as f:
    i,o=f['inc'],f['obs']
for n in (688,800):
    a,r=model.run('grain','dense',i,o,n=n)
    assert r['gate']
    with open('mesh'+'/fixed'+str(n)+'.json','x') as fp:json.dump(r,fp)
    np.savez_compressed('mesh'+'/fixed'+str(n)+'.npz',inc=i,obs=o,fields=a)
    print(n,r['seconds'])
