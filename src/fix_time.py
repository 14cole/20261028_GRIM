"""Measure the total price of correction plus a tighter fit on a known failing mesh."""
import numpy as np
import json,sys
from pathlib import Path
from unittest.mock import patch
import model
from audit import grid
if __name__=='__main__':
    arm,rep=sys.argv[1:]
    i,j=grid('688',folder='extra')
    key='extra/grain-688-w' if arm=='weighted' else 'correction/extra/grain-688-h'
    target=1e-12 if arm=='weighted' else 5e-13
    with patch.object(model.hm,'TOLERANCE',target):
        x,r=model.run('grain','weighted',i,j,n=688)
    assert np.array_equal(x,np.load(key+'.npz')['fields']) and r['gate']
    assert all(o['tolerance']==target for o in r['ops'])
    with open('cost/'+arm+'-'+rep+'.json','x') as f:json.dump(r,f,indent=1)
    print(arm,rep,r['seconds'],r['rss'],r['requests'],flush=True)
