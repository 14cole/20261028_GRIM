import concurrent.futures, hashlib, json, subprocess, sys
from pathlib import Path
repo = "repos/14cole/20261028_GRIM"
review = 'audits/claude-2026-12-04/pr32-review'
refs = {
 '9e2fd3b': [review+'/',*['audits/claude-2026-12-04/'+p for p in
      ('pr31-review/results/pent500_13_prod.npz','pr31-review/results/pent500_13_prod.json',
       'dense-reprice-check/results/strip382_6_dense.npz','dense-reprice-check/results/strip382_6_dense.json',
       'certified-retry/results/strip382_13.npz','certified-retry/results/pent500_13.npz')]],
 'f7f3c3f': ['audits/codex-2026-12-04/pr31-crosscheck/final-head/strip495/'+f for f in ('case.npz','summary.json')]}
base = Path(sys.argv[1]) if len(sys.argv)>1 else Path('sources')
def gh(url, raw=False):
    return subprocess.check_output(['gh','api']+(['-H','Accept: application/vnd.github.raw+json'] if raw else [])+[repo+url])
def fetch(obj):
    path, sha = obj; dst = base/path
    def valid(d):
        return hashlib.sha1(b'blob '+str(len(d)).encode()+b'\0'+d).hexdigest()==sha
    if not dst.exists() or not valid(dst.read_bytes()):
        d=gh('/git/blobs/'+sha,raw=True); assert valid(d),path
        dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(d)
    return path,sha
items=[]
for commit, names in refs.items():
    tree=json.loads(gh('/git/trees/'+commit+'?recursive=1'))
    assert not tree['truncated']
    rows=[(row['path'],row['sha']) for row in tree['tree'] if row['type']=='blob'
          and any(row['path'].startswith(n) if n.endswith('/') else row['path']==n for n in names)]
    for n in names: assert any(p.startswith(n) if n.endswith('/') else p==n for p,s in rows),n
    items.extend(rows)
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    pinned=dict(pool.map(fetch,items))
(base/'blobs.json').write_text(json.dumps(pinned,indent=2))
print('verified', len(pinned),'git blobs')
