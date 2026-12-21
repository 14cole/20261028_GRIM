# Research reproduction · G2D-0036

[Original plan](https://github.com/14cole/20261028_GRIM/blob/4468617af71b1bf5c5b4ca8018bbe58653dbe894/PLAN.md) · [Extension design](https://github.com/14cole/20261028_GRIM/blob/e8f0312fb649c63ad7a603b2aed2c71d7cb60430/extension/PLAN.md). The first plan and case generator were committed locally before generating the original results. The extension design was committed before additional test18–test25 data. These commits establish the sequence of the study. This is internal testing by the developer of the diagnostic. Independent confirmation is pending.

## Offline

From this archive, run `sha256sum --quiet -c SHA256SUMS.txt` and `python3 -IB verify.py`. The latter uses the standard library to check the recorded values, denials, placements and timing digests. It cannot recreate dense solutions or prove the code was run. The [compact scorecard](audit.csv) is a convenience view of the stock audits. For exact assertions use the JSON records.

## Pinned input directories

Inspect the sources before running any code. No installation, GitHub request or desktop configuration is performed by these scripts. Work only in isolated scratch on Linux. Use a trusted, existing interpreter with NumPy, SciPy and the normal solver dependencies. The reference host was x86-64 with four CPU cores of quota, a 16 GiB memory limit, CPython 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. Solver runs used the shipped native library. The test harnesses use process-level hooks and private solver interfaces, so use a fresh interpreter for every run.

* **B** is tools/GHOST under [main](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4).
* **K** is the [same-mesh driver](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5). Its src/sample.py performs the direct-RHS dense LU reference, compares every RHS array, saves matched matrices and recomputes residuals. Its series.py supplies the separate cylinder reference.
* **Q** is the [bounded selector](https://github.com/14cole/20261028_GRIM/tree/b84776992e66db44383559885b93302bdfe8e9e3).
* **H** is the [prior paired recovery and eight-row diagnostic](https://github.com/14cole/20261028_GRIM/tree/19b0bc12f9485e7c6d1a797e7402960333d970a6). Its scripts/paired.py performs the paired update. followup/probe.py supplies the two normalization metrics.
* **L** is the [earlier control and single repair](https://github.com/14cole/20261028_GRIM/tree/bf8455f9c3c1191b3c95b93077433de415e40120) for the historical case.
* **D** is this archive, **P** the absolute interpreter path. Export absolute paths and a scratch TMPDIR with space for dense references. The original run used temporary RAM-backed storage. Keep scratch separate from all reference directories.

## Running the study

In a fresh Bash shell after exporting the variables above, use the following commands. Each audit script can leave several GiB of temporary matrices in TMPDIR. Use disposable scratch and retain only compact data. Keep each test group in a distinct temporary directory when constrained. Inspect failures and counts before moving on. The parallel batches were used for numerical tests only. Run the timing script with no concurrent work.

```bash
set -eu
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
cd "$K"
source src/env.sh "$B"
export PYTHONPATH="$D/scripts:$H/scripts:$PYTHONPATH:$Q/scripts:$H/followup"
export R=$(mktemp -d)
export OUT=$R/raw COL=$R/extension/projections DEST=$R/extension/solves
mkdir -p "$OUT" "$COL" "$DEST" "$R/timed"
bash "$D/scripts/audit.sh"
"$P" -B "$D/scripts/placement.py" "$OUT" > "$OUT/placements.json"
bash "$D/scripts/challenges.sh"
bash "$D/scripts/column_study.sh"
"$P" -B "$D/scripts/placement.py" "$OUT" "$COL" > "$R/extension/placements.json"
bash "$D/scripts/second.sh"
export V=$(mktemp -d)
"$P" -B "$L/scripts/salvage.py" repair
"$P" -B "$L/scripts/salvage.py" control
"$P" -B "$D/scripts/natural.py" columns "$R/extension/air-columns.json" "$V"
"$P" -B "$D/scripts/natural.py" repair "$R/extension/air-rows.json" "$V"
"$P" -B "$D/scripts/bench.py" "$OUT" "$DEST" "$R/timed"
cp "$D/verify.py" "$R/"
"$P" -IB "$R/verify.py"
```

The archived eight-row historical replay is named air-rows.json. The harness uses policy name repair. The historical reference fields were reused after checking their digests against the earlier records. Some diagnostics in the actual run shared a host, including the column replay. Do not compare their elapsed times. Benchmark timings use separate processes run one at a time. One initial lobes0 smoke run was excluded from timing.

## Definitions

* **Detection** in screen36.py and transaction.py reuses the highest calibration score across both channels and both normalizations, followed by the original independent draw. The extra rows are fixed stratified choices from the worst leaf after removing calibration and holdout rows. The second study adds a column estimate and a full-row confirmation. No fitted values, validation thresholds or holdout choices are changed for any stock comparison. The harness requests diagnostic results even on a failed quality gate. Always check the recorded gate and external audits separately.
* **Injected cases** change factors before their worker checksum. local skips both original samples. away moves the fault to a disjoint list. gap also avoids the eight extra rows. tiny hits one whole list row. needle changes one near entry in one channel outside both probes. hidden hits two lists, skipping the original rows. conflict leaves two damaged lists visible to the normal holdout. stockhit spares calibration only. These are synthetic tests with placement knowledge. Probe selection and repair attribution do not receive the injection map. The act of injection has negligible but unmeasured overhead.
* **Repair** uses the pre-existing three-list selector on every failing row, then requires a single common low-rank list. If both polarizations share layout, ledger and validation draw, the overlay reserves working memory, reconstructs that list in both channels and rechecks all original and supplementary evidence on private drafts. It then checks calibration, two fresh holdouts, original layout, ledger and integrity before the joint assembly can return. Old data are not credited early. A denial does not publish a draft. This is an experiment on in-memory paired construction. The injected cancellation and memory errors test the hook in isolation.
* **Audits** use material snapshots generated from the case formulas. The extended cases reuse the same geometric families with new seeds, rotations, offsets, frequencies and material combinations. pinching spacing is prescribed on the continuous parameterization. Actual polygon distances can differ. Timed solves preserve two 256+105 angular batches in the audit reference. The 29 original census logs end with -list.json. Per-mask counts are from the offline simulator, never counted as field solves. Challenge records report reference-derived metrics under checks, summed per-channel counters and any supplemental event. For a paired build, both channels report the same shared geometry queries. A tiled fallback can omit discarded assembly work from its final counters. Use wall time for the complete request.
* **Timing** uses one thread, fresh processes and three orderings (forward, reverse, rotated) per geometry. The clock inside the harness surrounds the full solver call and excludes preparing snapshots and reading back the reference. Peak resident memory includes interpreter and solver. Validation, estimates and total assembly time overlap. Numerical audits and root time calculations are intentionally separate. Expect backend-specific rounding across platforms.
