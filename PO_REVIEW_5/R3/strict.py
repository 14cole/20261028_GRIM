"""The Round 3 acceptance suite reports expected failures as failures."""
from testbed import *
import run as suite
import json
from contextlib import nullcontext
from probe import checked

which=sys.argv[1]
f=OUT/('strict' if which=='submission' else 'strict_trial')
sys.argv=[sys.argv[0],'--write',str(f)]
with (checked() if which=='trial' else nullcontext()):
    rc=suite.main()
origin()
prior=json.loads((REPO/'PO_REVIEW_4/R1_new/patched/observations.json').read_text())
if rc!=1 or json.loads((f/'observations.json').read_text())['status']!=prior['status']:
    raise RuntimeError('Unexpected test outcomes')
print('The joint and outline tests pass. Six independent failures remain.')
