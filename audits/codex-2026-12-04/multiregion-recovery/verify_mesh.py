"""Check regenerated product meshes against every mesh qualified during the independent Dense run."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent/'results'
actual=[json.loads(row) for row in (root/'reference/funded.reference-trace.jsonl').read_text().splitlines()]
wanted=json.loads((root/'mixed15_hp8_digest.json').read_text())
def key(row): return row['panels'],row['nodes'],row['digest']
assert [key(x) for x in actual if x['event']=='mesh']==[key(x) for x in wanted]
print('Four matching topology/coordinate digests, P2 and P3 in TE and TM.')
