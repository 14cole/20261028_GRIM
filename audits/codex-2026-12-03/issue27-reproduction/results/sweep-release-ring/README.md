# Full two-frequency release run

Both frequency workers published under their original reservations at release commit 2540a9e. The callback indicated that recovery had saved each result in its worker. Each independently reopened result carries the matching two-CPU, 3.443264365 GiB worker allocation and passed its fixed-mesh quality gate. The sweep returned 720 complex fields, two polarizations at 180 angles per frequency. Reopening the two frequency records reproduced the returned values bit for bit.

From a repository containing both commits, the following commands repeat the full sweep on Linux. The recorded KVM allocation was pinned to four distinct guest core IDs with no visible SMT siblings and a four-CPU cgroup quota. Adjust the CPU list for another machine. The source checkout's Python runtime dependencies must be installed.

```bash
repo=$(git rev-parse --show-toplevel)
area=$(mktemp -d)
mkdir -p "$area/product"
git -C "$repo" archive 2540a9e tools/GHOST | tar xf - -C "$area/product"
git -C "$repo" show b179bce:audits/claude-2026-12-02/admission-review/sweep.py > "$area/sweep.py"
git -C "$repo" show b179bce:audits/claude-2026-12-03/issue27-retained-tile/results/ring.geo > "$area/ring.geo"
cd "$area"
OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 taskset -c 0,1,2,3 python sweep.py --root product --geo ring.geo \
  --freqs 3.0,3.06 --budget 9 --factorization compressed --workers auto --no-interactive --out release-ring
```

The primary comparisons use the independently archived Dense fields and the published explicitly serial Compressed fields in ring_serial.npz at b179bce. summary.json also reports errors against the public Dense and trim-patched fields. All comparisons use the same angles and the peak of each individual reference channel and frequency. Elapsed times are single-run measurements.
