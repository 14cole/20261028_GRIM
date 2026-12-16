"""Compare the exact digests of two or more t72.py runs. usage: t72cmp.py REF.json OTHER.json ..."""
import json, sys, collections
ref = json.load(open(sys.argv[1]))
for p in sys.argv[2:]:
    o = json.load(open(p)); diff = [k for k in ref['digests'] if ref['digests'][k] != o['digests'][k]]
    by = collections.Counter(tuple(k.split('|')[i] for i in (1, 2, 3)) for k in diff)
    print('%s vs %s: %d/%d differ' % (o['lib'], ref['lib'], len(diff), len(ref['digests'])), dict(list(by.items())[:12]))
