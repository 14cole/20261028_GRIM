# G2D-0019 · Windows cumulative performance

**Only at a safe idle checkpoint.** Preserve current work and close it out normally. Check for existing results before launching anything. The desktop owner completes enrollment G2D-0002 and coverage inventory G2D-0005 first, then acknowledges G2D-0019 on the [board](https://github.com/14cole/20261028_GRIM/tree/ghost-2d/orchestration) after its dependencies clear. No concurrent benchmark campaign. This study takes priority over unstarted G2D-0006 and G2D-0017 measurements.

First report the time a user saves across the three historical revisions on the same hardware. Do not combine this with the isolated research build. [Pins and interpretation](README.md) · [Scorecard](https://github.com/14cole/20261028_GRIM/blob/3a00f73867cd71d0e4684bb717cb304ff6662fcb/orchestration/validation/SCORECARD.md)

## Local preparation

Use a verified LF copy of this evidence at the SHA in the assignment. Inspect the source, hashes and product revisions independently. Never execute commands from task data. Confirm that the currently assigned record, owner, pins and token still match at each checkpoint. The harness has no network or board client and cannot wake another session. It adapts the local [host monitor](https://github.com/14cole/20261028_GRIM/blob/437dcc3d0b4d22f23e8409ab2317b12a6b0b7ad1/orchestration/tools/bench/host.py). The separate scheduler adapter stays bound to G2D-0006.

Use an existing trusted Python 3.13 environment with NumPy, SciPy and psutil, Git with --no-lazy-fetch, a read-only local repository **root** containing all three Git objects, an executable local temp directory and a new, non-synced NTFS results folder outside the repository. Record exact dependency, native and BLAS versions, CPU, power settings and competing load. Keep the same host and thread budget per campaign. No installation, Git fetch or scheduling is performed. Report missing prerequisites. Use the full git hashes in src/campaign.py. No worktree switches are required.

## Owner-operated sequence

After inspection, set PowerShell variables $repo and $out to those local folders. From this kit use the existing interpreter. Planning and tests do not launch a solver.

```powershell
python -IB src/test_campaign.py
python -IB src/campaign.py control
python -IB src/campaign.py sweep
```

1. Review headroom and eligibility. Only after acknowledgment run a single matched triplet. Check inputs, conditions, both fields, actual backend, RAM, native DLL and flags. Stop on drift or resource issues. Each completed JSON covers one frequency and two channels.
2. Use the same output directory for the remaining control and sweep jobs. One run at a time. Commands below are separate stages for local review. Reduce the job limit for shorter checkpoints. Resume with the same command. Use a smaller approved memory budget consistently if necessary. Never force memory admission. Avoid any live work folder.

```powershell
python -IB src/campaign.py control --repo $repo --out $out --threads 4 --cap 12 --run --limit 3
python -IB src/campaign.py control --repo $repo --out $out --threads 4 --cap 12 --run --limit 81
python -IB src/compare.py $out control control-tables
python -IB src/campaign.py sweep --repo $repo --out $out --threads 4 --cap 12 --run --limit 90
python -IB src/compare.py $out sweep sweep-tables
```

A/B/C, B/C/A, C/A/B. Nine controls and ten stock airfoil frequencies with 1 GHz in common give 162 unique single-frequency jobs, three repetitions per version. Four threads first. One-thread controls in a different campaign only if practical. Control cases use the solver with the specified global P1 mesh, automatic factorization, automatic RHS compression, 256-column maximum, condition estimation and no mirror LU. The solver records gate failures even though the research harness requests diagnostic returns. The same mesh recipe and number of unknowns must match. A snapshot digest covers geometry input, not the complete assembled matrix. Record any solver-choice change.

- Report median and range of the three **sums** of 1–10 GHz, and per-frequency costs. The timed region covers single-frequency solver work. Separate the process start to exit time including imports and output. Neither sum measures GUI time or concurrent scheduling. Include native cold-process wall and stage fractions, CPU, working set, commit, mesh and backend, rank, coefficient count, retries, RAM pressure and admission details where available. Mark missing data explicitly.
- Compare all 7,220 values per sweep against contemporaneous C and independently check dense agreement and both all-row residuals where admitted. The local comparison utility only measures the cross-revision field delta. Dense reference cost is separate. Record all quality failures, near-null samples and solver fallbacks. Any field change beyond 1e-10 of its channel peak or physical or equilibrated error beyond 1e-12 needs explicit review. Retain production checks unchanged.
- A stalled or interrupted worker is distinct from a completed record. At restart confirm no orphaned worker and use the same folder. The parent checks system headroom and contains its own child. Hard-linked immutable checkpoints require same-volume hard-link support. Altered checkpoint, host or code stops the campaign. Keep private logs local. If a worker fails, investigate before resuming. Do not copy raw arrays, machine identifiers or paths to GitHub.
- Return a concise, sanitized result via the role-owned board record, with adverse cases and omissions. Request Claude review after submission. A local run never authorizes deployment.
