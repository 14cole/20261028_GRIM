"""Fetch Claude's raw field, resource and event records at the reviewed commit."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import json
import base64
import hashlib
ROOT = Path(__file__).resolve().parent
BASE = 'repos/14cole/20261028_GRIM/contents/audits/claude-2026-12-06/pr34-dense-pool-partner/results/runs'
REF = 'ceca75e'
def api(path):
    return subprocess.check_output(['gh','api','-H','Accept: application/vnd.github.raw+json',BASE+path+'?ref='+REF])
def fetch(item):
    name, file = item
    dest = ROOT/'runs'/name/file
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.is_file(): return
    doc=json.loads(subprocess.check_output(['gh','api',BASE+'/'+name+'/'+file+'?ref='+REF]))
    data=base64.b64decode(doc['content'])
    assert len(data)==doc['size'] and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==doc['sha']
    dest.write_bytes(data)
names = sorted(e['name'] for e in json.loads(api('')))
files = ['run.npz','run.events.jsonl','run.json','run.launch.json','run.rss.csv.gz']
with ThreadPoolExecutor(max_workers=5) as pool:
    list(pool.map(fetch,[(n,f) for n in names for f in files]))
print(len(names),len(files),sum(p.stat().st_size for p in (ROOT/'runs').glob('*/*')))
