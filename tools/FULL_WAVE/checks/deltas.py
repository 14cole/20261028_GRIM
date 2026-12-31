"""Report peak-normalized changes for saved profile runs."""
import sys
from pathlib import Path
import json
import numpy as np
from .metrics import score


def deltas(old, new, cases):
    for line in Path(cases).read_text().splitlines():
        r = json.loads(line)
        key = f"{r['name']}-{r['ghz']:g}"
        a, b = (np.load(f'scratch/{prefix}-{key}.npy') for prefix in (old,new))
        yield dict(name=r['name'],ghz=r['ghz'],reference=old,candidate=new,
                   **score(b[:,:2],a[:,:2]),all_pol_peak=float(abs(a-b).max()/abs(a).max()))


if __name__=='__main__':
    for result in deltas(*sys.argv[1:]):
        print(json.dumps(result))
