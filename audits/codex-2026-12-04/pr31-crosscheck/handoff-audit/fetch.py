"""Download the two pinned audit inputs used by verify.py, verifying Git blob IDs."""
from concurrent.futures import ThreadPoolExecutor
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(sys.argv[1])
REPO = "repos/14cole/20261028_GRIM"
REVIEW = "e4343b6ce6e628b87c13d9b001e4c8546992c91b"
EVIDENCE = "111f88b172fde4cd5c7d1b09e6df2b78c916bcce"
CDIR = "audits/claude-2026-12-04"
ZDIR = "audits/codex-2026-12-04/certified-dense-recovery"

def read(path, ref):
    cmd = ["gh", "api"]
    return subprocess.check_output(cmd + [f"{REPO}/contents/{path}?ref={ref}"])

def save(item):
    path, ref, oid = item
    out = ROOT / path
    if not out.exists():
        doc = json.loads(subprocess.check_output(["gh", "api", f"{REPO}/git/blobs/{oid}"]))
        data = base64.b64decode(doc["content"])
    else:
        data = out.read_bytes()
    header = f"blob {len(data)}\0".encode()
    if hashlib.sha1(header + data).hexdigest() != oid:
        raise RuntimeError(f"Git blob checksum mismatch: {path}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)

documents = []
for path, ref, predicate in [
    (CDIR + "/pr31-review", REVIEW, lambda n: n in ("REPORT.md", "PLAN.md", "score.py", "cert.py", "witness_linalg.py")),
    (CDIR + "/pr31-review/results", REVIEW, lambda n: n.endswith((".npz", ".json"))),
    (CDIR + "/dense-reprice-check/results", REVIEW, lambda n: n in ("strip382_6_dense.npz",)),
    (CDIR + "/certified-retry/results", REVIEW, lambda n: n in ("pent500_13.npz", "chev410_6.npz", "strip382_13.npz")),
    (ZDIR, EVIDENCE, lambda n: n in ("ARCHIVE.json", "EVIDENCE.zip"))
]:
    listing = json.loads(read(path, ref))
    documents.extend((o["path"], ref, o["sha"]) for o in listing if predicate(o["name"]))
with ThreadPoolExecutor(max_workers=4) as workers:
    list(workers.map(save, documents))
print(f"{len(documents)} Git blobs verified")
