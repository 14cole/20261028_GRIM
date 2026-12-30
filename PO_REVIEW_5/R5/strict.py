"""Strict suite on the two experimental patches together."""
from slot import *
import run as suite
import json
folder=OUT/'strict'
sys.argv=[sys.argv[0],'--write',str(folder)]
with independent(), checked():
    rc=suite.main()
origin()
prior=json.loads((BASE.parent/'R3/evidence/strict/observations.json').read_text())
if rc!=1 or json.loads((folder/'observations.json').read_text())['status']!=prior['status']:
    raise RuntimeError('Unexpected test outcomes')
print('The joint and outline tests pass. Six independent failures remain.')
