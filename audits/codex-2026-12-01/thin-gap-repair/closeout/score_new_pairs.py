"""Cross-score fresh native blocks with the independent graded reference and candidate archive."""
import argparse
import json
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("evidence", type=Path)
parser.add_argument("fresh", type=Path)
args = parser.parse_args()

with np.load(args.evidence / "fixtures2.npz") as f:
    degree = f["degree"]
    lengths = np.array([max(np.linalg.norm(b-a), np.linalg.norm(d-c))
                        for a, b, c, d in zip(f["o0"], f["o1"], f["s0"], f["s1"])])
    in_range = lengths * np.array([abs(complex(k)) for k in f["k"]]) <= 3.
with np.load(args.evidence / "ref2.npz") as r:
    ref = r["ref"]
    assert np.all(r["spread"] <= 1e-11)
with np.load(args.evidence / "new_pr11_native_single.npz") as a:
    archived_status, archived = a["status"], a["res"]
with np.load(args.fresh) as fresh:
    status, blocks = fresh["status"], fresh["res"]
assert np.all(status[in_range] == 1) and np.all(status[~in_range] == 2)
assert np.array_equal(status, archived_status)
worst_block, worst_moment = np.zeros(2), np.zeros(2)
moments = 0
identical = 0
for i in np.flatnonzero(in_range):
    size = int(degree[i]) + 1
    a, b = blocks[i,:,:size,:size], ref[i,:,:size,:size]
    identical += int(np.array_equal(a, archived[i,:,:size,:size]))
    error = np.abs(a - b)
    norms = np.linalg.norm(b.reshape(2,-1), axis=1)
    for ch, norm in enumerate(norms):
        if norm == 0:
            assert not error[ch].any()
            continue
        worst_block[ch] = max(worst_block[ch], np.linalg.norm(error[ch]) / norm)
        include = np.abs(b[ch]) > 1e-6 * norm
        moments += int(np.count_nonzero(include))
        if np.any(include):
            worst_moment[ch] = max(worst_moment[ch], np.max(error[ch][include] / np.abs(b[ch][include])))
assert max(*worst_block, *worst_moment) <= 1e-8
print(json.dumps(dict(cases=len(status), returned=int(in_range.sum()), over_limit=int((~in_range).sum()),
                      within_range_bit_identical_to_archive=identical, significant_moments=moments,
                      max_own_block_relative=worst_block.tolist(), max_significant_moment_relative=worst_moment.tolist()), indent=2))
