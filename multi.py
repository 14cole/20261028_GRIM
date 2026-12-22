"""Scoped combination test, including an inactive and one selected geometry."""
import trial57 as tr
import sys,norm57,os
from pathlib import Path
import json
key,tag,arm,seed=sys.argv[1:]
norm57.install(check=True)
tr.main(key,arm,tag,int(seed),4)
file=tr.D/'work'/key/(tag+'.json')
r=json.loads(file.read_bytes())
r['norm']=norm57.stats
file.write_text(json.dumps(r,allow_nan=False)+'\n')
if arm=='pow' and key not in ('contrast100','stack'):assert 'layers' not in r['events']
