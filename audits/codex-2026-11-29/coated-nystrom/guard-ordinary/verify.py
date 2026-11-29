"""Recheck the saved result files and the augmented solver's QR factorization."""
import json
from pathlib import Path
import sys
import numpy as np
from scipy import linalg
from measure import guarded_solve,study

data=Path(sys.argv[1])
rows=json.loads((data/"summary.json").read_text())
assert len(rows)==8
previous={}
for row in rows:
    name=f"{row['scene']}_{row['trial']}_{row['route']}"
    with np.load(data/name/"fields.npz") as output:
        for pol in ("TE","TM"):
            values=output[pol]
            k=row["scene"],row["route"],pol
            if k in previous: np.testing.assert_array_equal(values,previous[k])
            previous[k]=values.copy()
            for suffix in ("s128","s32_p2"):
                with np.load(study/"reference"/f"{row['scene']}_{suffix}.npz") as reference:
                    assert np.array_equal(output["angles_deg"],reference["angles_deg"])
                    ref=reference[pol]
                    error=float(np.max(abs(values-ref))/np.max(abs(ref)))
                    assert error==row["reference_errors"][suffix][pol]
rng=np.random.default_rng(72048)
operators=[rng.normal(size=s)+1j*rng.normal(size=s) for s in ((48,48),(48,19),(13,48),(13,19))]
a,b,c,g=operators
actual,_=guarded_solve(a,b,c,g)
e=np.vstack([a,c]);f=np.vstack([b,g]);norm=np.linalg.norm(e,axis=0)
expected=linalg.lstsq(e/norm,f,lapack_driver="gelsy",check_finite=False)[0]/norm[:,None]
mismatch=np.max(abs(actual-expected))/np.max(abs(expected))
assert mismatch<1e-13
print("Both repeats bit-identical for each route; all 32 saved reference comparisons match exactly.")
print("Pivoted QR maximum relative coefficient discrepancy from GELSY:",mismatch)
