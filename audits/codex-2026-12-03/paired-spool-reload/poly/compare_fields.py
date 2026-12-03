"""Compare both complete complex fields with independent assembly."""
import json
import sys
from pathlib import Path
import numpy as np

reference=np.load(sys.argv[1])
assert reference.shape==(2,180)
results={}
for path in map(Path,sys.argv[2:]):
    field=np.load(path)
    assert field.shape==reference.shape
    errors=np.max(abs(field-reference),axis=1)/np.max(abs(reference),axis=1)
    results[path.stem]=dict(identical=field.tobytes()==reference.tobytes(),errors=errors.tolist())
print(json.dumps(results,indent=2))
