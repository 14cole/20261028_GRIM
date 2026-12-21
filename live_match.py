"""Check the instrumented dispatch on a nontrivial fit with the test bindings."""
from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
arm=sys.argv[1]
assert arm in ('energy','local')
if arm=='energy':sys.path.insert(0,str(root/'enhanced'))
import trial,live,localfix
install=localfix.install
def bind(h,key):
    install(h,key)
    live.rebind(h)
localfix.install=bind
path=root/'local'/('bind-'+arm)
path.mkdir(exist_ok=False)
trial.entry('contrast40',arm,0,path,'control')
ref=json.loads((trial.ROOT/'data/contrast40'/(arm+'0.json')).read_bytes())
new=json.loads((path/'control.json').read_bytes())
for key in ('scene','mesh','quality','seeds','fields','parts','batches','correction'):assert ref[key]==new[key],key
print(arm,'identical')
