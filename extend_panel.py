"""Match complete solution batches before transferring measured dense errors across identical captures."""
import sys,os,subprocess,json
from pathlib import Path
d=Path(__file__).resolve().parent
for k in 'skew750 contrast40 cyl384 cyl768 offset insert insert35 offsetP2 weak core loss stack'.split():
    p=d/'work'/k
    def get(tag):return json.loads((p/(tag+'.json')).read_bytes())
    def launch(arm,tag):
        if not (p/(tag+'.json')).exists():
            subprocess.run([sys.executable,str(d/'run.py'),k,arm,tag],check=True)
    launch('scoped','calibrated')
    a,b=get('rows'),get('calibrated')
    if any(a[x]!=b[x] for x in ('batches','fields','mesh','scene')):
        print('new audit',k,flush=True)
        launch('dense','fresh')
