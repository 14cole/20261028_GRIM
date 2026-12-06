"""Fetch and verify each pinned blob used by this audit via authenticated GitHub CLI."""
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = 'repos/14cole/20261028_GRIM'
REPORT_COMMIT = 'f2727f0'
PLAN_COMMIT = 'cf3917d'
DIR = 'audits/claude-2026-12-06/backend-investigations'

def get(path, raw=False):
    options = ['-H', 'Accept: application/vnd.github.raw+json'] if raw else []
    return subprocess.check_output(['gh', 'api', *options, f'{REPO}/{path}'])

def blob_id(data):
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\x00' + data).hexdigest()

def load(out):
    repo_tree = json.loads(get(f'git/trees/{REPORT_COMMIT}?recursive=1'))
    assert not repo_tree['truncated']
    folder = next(r for r in repo_tree['tree'] if r['path'] == DIR)
    tree = json.loads(get(f"git/trees/{folder['sha']}?recursive=1"))
    blobs = sorted([r for r in tree['tree'] if r['type']=='blob'], key=lambda r: ('/' in r['path'], r['path']))
    assert not tree['truncated']
    def fetch(row):
        dst = out/row['path']
        if dst.exists() and blob_id(dst.read_bytes()) == row['sha']:
            return
        data = get('git/blobs/'+row['sha'], True)
        assert blob_id(data) == row['sha']
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
    with ThreadPoolExecutor(6) as p:
        list(p.map(fetch, blobs))
    plan = get(f'contents/{DIR}/PLAN.md?ref={PLAN_COMMIT}',True)
    assert plan == (out/'PLAN.md').read_bytes()
    (out/'blob-ids.json').write_text(json.dumps({r['path']: r['sha'] for r in blobs},indent=2)+'\n')
    print('verified',len(blobs),'blobs and prospective plan')

if __name__=='__main__':
    load(Path(sys.argv[1]) if len(sys.argv)>1 else Path('source'))
