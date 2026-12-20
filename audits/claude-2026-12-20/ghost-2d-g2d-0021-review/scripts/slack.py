"""Reviewer's property test of the study's copy-allowance function (reserve.txt, executed from the patched scheduler module of the scratch tree).
Checks on random all-dense plans: every grant grows by the same non-negative amount, capped by the copy margin; the `width` largest grants still fit
the available memory; nothing changes for mixed plans, disk plans, width 1, or fewer jobs than workers.  usage: slack.py SCHED_TREE [N]"""
import sys, random, math, copy
sys.path.insert(0, sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 200000
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.linalg.residual_spool import COPY_MARGIN_BYTES
cap = COPY_MARGIN_BYTES/1024**3; rnd = random.Random(20261220); grew = same = 0; worst = 0.0
for i in range(N):
    width = rnd.randint(1, 16); n = rnd.randint(1, 64); avail = rnd.choice([rnd.uniform(0.1, 64), rnd.uniform(0.01, 2), float('inf'), float('nan')]) if rnd.random() < .1 else rnd.uniform(0.2, 40)
    recs = [dict(memory_gib=rnd.choice([rnd.uniform(0.01, 12), rnd.uniform(1e-6, 0.1)]), selection=dict(selected='dense' if rnd.random() < .97 else 'compressed'), temporary_disk_bytes=0 if rnd.random() < .98 else 5) for _ in range(n)]
    before = copy.deepcopy(recs); fs._fund_copy_slack(recs, width, avail); d = [a['memory_gib'] - b['memory_gib'] for a, b in zip(recs, before)]
    eligible = width >= 2 and n >= width and all(r['selection']['selected'] == 'dense' and not r['temporary_disk_bytes'] for r in before)
    top0 = math.fsum(sorted((r['memory_gib'] for r in before), reverse=True)[:width])
    if not eligible or not math.isfinite(avail - top0) or avail - top0 <= 0:
        assert all(x == 0 for x in d), (i, 'changed an ineligible plan'); same += 1; continue
    assert all(x >= 0 for x in d) and max(d) - min(d) <= 1e-12*max(1, max(r['memory_gib'] for r in recs)) and max(d) <= cap*(1 + 1e-12), (i, d[:3])
    top1 = math.fsum(sorted((r['memory_gib'] for r in recs), reverse=True)[:width]); assert top1 <= avail*(1 + 1e-12), (i, top1, avail); worst = max(worst, top1/avail); grew += 1
print('scenarios', N, 'funded', grew, 'unchanged', same, 'copy margin GiB', cap, 'largest funded top-group / available', worst)
