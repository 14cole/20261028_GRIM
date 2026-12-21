# GHOST 2D · Localized matrix error and Windows recovery

21 December 2026 · Isolated cloud evidence · Research only

[Selective refinement and airfoil repair](REFINEMENT.md) · [Memory accounting](ACCOUNTING.md) · [Dense comparisons](audit.csv) · [Solver timings](times.csv)

**The strongest lead is a bounded repair after a real sampled rejection.** The Linux 8 GHz airfoil reproduction recovered by recomputing one interaction list. Independent unseen samples passed. A separate row rule cleared all physical and equilibrated violations in a small nine-case grid, with remaining field failures on two high-contrast bodies. The Windows spool refusal warrants fresh native telemetry. No approval for production, automatic selection, changing gates or increasing memory limits.

## Scope

Linux x86-64, Intel Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. The Windows machine, running jobs, PRs, main and other evidence branches were untouched. Conditions above 1e6 remain failures. The 1e−12 physical and equilibrated comparisons and 1e−10 peak-normalized field comparison remain in force. Low fields, phase and dB are exploratory. Analytical agreement is limited to the concentric control.

Read the scripts before use. This stand-alone tree is an evidence package. Its scripts are research harnesses using local substitutions in disposable processes. Never point their scratch output at production data or an existing campaign. To verify the manifest, recompute the CSVs in memory and check the compact records from the top of this tree, use a standard-library Python 3.13 process.

```bash
python3 -IB verify.py
```

The verifier does not repeat any numerical solve. Observations omit full matrices, solutions and scratch paths. The two early 8 GHz operator-only probes originally hashed the local source-path field along with the input. For publication the local digest is omitted from those records. The reproduction script uses the portable encoding. Both full solves verified the portable hash before assembly. The first timing references did not record stage timings. Audit runs often shared the CPU. Only the standalone pairs in times.csv are intended for elapsed-time analysis.

## Reproduction

Use a disposable checkout of [main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4), plus the [two-overlay kit](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5). Follow that kit for dependencies, verification and preparation. BASE is the pristine tools/GHOST directory. X is the tools/GHOST export after correction.patch and consistency.patch only. The hmatrix.py SHA-256 digests are 33174230a303396074bddde4b4a7f4f691f356f454b784706c5a6e483c29c50b for pristine and f819f812315b3c1269674dd9537dd428e25c4b9d928e9209dc36d2b20ea8bf13 for the overlay. Set P to the absolute Python interpreter path, K to the prior kit, E to this evidence directory. Set TMPDIR to a private empty scratch location with room for dense captures. For the small Linux disk-path checks the scratch was temporary RAM-backed storage without a forecast discount. That exercise does not measure physical disk performance.

```bash
export BASE X P K E TMPDIR
export V=$(mktemp -d)
cp "$E"/scripts/* "$V"/
cd "$K"
source src/env.sh "$X"
"$P" -B "$V/properties.py"
AUD=2 bash "$V/probe.sh" orig base svd
bash "$V/grid.sh"
bash "$V/holds.sh"
bash "$V/lean.sh"
# Run timings alone, with no other benchmark in flight.
bash "$V/time16.sh"
bash "$V/op.sh" base row
source src/env.sh "$BASE"
"$P" -B "$V/salvage.py" repair
"$P" -B "$V/salvage.py" control
"$P" -B "$V/account.py"
"$P" -B "$V/restoretest.py"
bash "$V/smoke.sh"
cp "$E/digest.py" "$V/"
"$P" -B "$V/digest.py" --create
```

The Linux host used fresh processes and separate temporary namespaces. Preserve outputs before releasing operator-owned scratch. The first two-overlay study uses the skew coating at 1 GHz. See holds.sh for exact variations, including a rotated mesh, magnetic loss, high contrast, P1 through P3 and asymmetric shapes. The smaller lean alternatives probe only selected cases. The assertion suite checks this published host. Other BLAS, seed and thread combinations can differ. Absolute time, memory and digests are not portable.

Issue #80 carries coordination only. Review any research countermeasure in a new isolated process, keeping the stock calibration, live reservation, integrity and release checks.

The field columns in audit.csv are channel maxima. Physical and equilibrated columns are maxima over both channels and all right-hand sides, with separate exceedance counts. The alternate controls are extra (one singular direction), row4 (four times the proposed row budget) and svd (one tenth of the original final SVD tail). The direct baseline is weighted in the small-grid compression study. The unchanged airfoil control uses standard compression. The first two small-grid attribution observations use the same underlying inputs and a diagnostic block product. Their text trace is in observations/attribution.txt. Published scripts add stage capture on the initial cases for consistency. The first accounting harness assertions assumed two already-refused negative headrooms would stay numerically equal and initially miscomputed one intermediate width. Corrected checks verify that both remain refused and that 2 GiB permits 194 columns under the intact product width rule.

Re-run the offline check in a clean checkout. It requires the published file set to remain intact. In the solver replay, direct use of digest.py expects the local matching filenames, precise operator counters and field hashes between timed and audited jobs. Keep any cross-platform disagreements for investigation. No automation runs the scripts from this repository.
