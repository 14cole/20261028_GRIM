# G2D-0011 · Pricing prior frequency results

**Advance only the multi-region experiment to independent validation.** A uniform increase would refuse valid sweeps. All calculations here use the direct Automatic fixed-mesh monostatic API. This targets completed result metadata, distinct from hierarchical rank, inverse storage and desktop worker admission.

[PR 78 baseline](https://github.com/14cole/20261028_GRIM/commit/d946ee125c5bda8de9567f71be65a50e74af705a) · [Earlier probes](https://github.com/14cole/20261028_GRIM/tree/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-frequency-forecast-d946ee12) · [Independent timings and live bytes](https://github.com/14cole/20261028_GRIM/blob/89117aabd2e957b0a8d5efd07529690b57977ee7/audits/claude-2026-12-20/ghost-2d-g2d-0008v2-0010-review/results/pr78_v2_runs.csv) · [Measured controls](data/summary.csv)

## Mechanism

The forecast reserves twice the accumulated bytes, once for prior results and once for merge workspace. At one ordinary angle, a hierarchical result on this build costs 1,296 B in rows plus an estimated 192 KiB in metadata, or 197,904 B total. Claude observed 205,937 B mean at 0.31 GiB. Raising the metadata estimate to 200 KiB gives 206,096 B, about 0.08% above that mean. Individual results can exceed it. At 297 prior results the difference adds 4.64 MiB to the reservation. A single flat allowance conflates formulation-specific diagnostics.

[Scoped candidate](scoped.py) adds 8 KiB per result only if the plan chooses compressed, advertises a hierarchical operator and includes a multi_region mesh. Unidentified plans, single dielectrics, sheets, dense and tiled pricing stay as reviewed. Live retained charges, budget, retry choices after admission, geometry and all numerical tests are intact. This is a Python research hook.

## Admission outcomes

| Request and GiB | PR 78 at 192 KiB | Flat 200 KiB | Scoped 200 KiB |
|---|---|---|---|
| Rotated pair, 300 × 1 at 0.31 | Admitted, 594 calls before failure¹ | Plan 298 refused | Plan 298 refused |
| Same at 0.32 | Completed 600 calls¹ | Admitted | Admitted |
| Rotated pair, 10 × 1 at 0.1998 | 18 calls before failure | Refused before solving | Refused before solving |
| Same at 0.1999 | Completed | Completed | Identical fields |
| Rotated pair, 2 × 1 at 0.196575 | 2 calls before failure | Refused before solving | Refused before solving |
| Single dielectric trap2, 2 × 1 at 0.189527738 | Completed | False refusal | Identical fields |
| Sheet bridge60, 2 × 1 at 0.222550809 | Completed | False refusal | Identical fields |

¹ The independent audit measured the complete 300-frequency paths including a 1,553 s late failure. This study repeated the admission boundary and used real shorter solves. No extrapolated seconds are counted as measured savings. Costs vary with other jobs on the shared Linux host. A plan is counted from one. The refusal plan includes the unsuccessful attempt. The decimal budgets for trap2 and bridge60 are rounded for display. The [edge test](edge.py) deliberately targets a narrow region just above the baseline admission minimum. These are counterexamples, not population refusal rates.

- 199 KiB also stopped the 0.31 GiB case, one plan later than 200. The 208 KiB probe refused the 0.1999 GiB run that completed twice at lower allowances.
- Postponing the extra cost for four hierarchical pairs (f4) left both short rotated cases failing late. It prices too little at a tight boundary, even when the first completed pair is lighter than average. Discard it.
- Single-dielectric and sheet first results were 176,407 and 198,241 B in the baseline edge runs. Short-run metadata varies with retries and angle batch reductions. The rows alone cannot establish sufficient capacity.
- The 192 vs 200 controls also exercised a compact dense request and ordinary tiled output at seven angles. Both matched bit for bit. Digest agreement tests preservation of output, with no new physical convergence claim.
- A 17-test focused run (16 PR tests plus 100 randomized mixed sweeps within one test) passed with f4. Uniform 200 failed just the assertion explicitly pinning the old 192 KiB charge. That result is included without changing the test. The scoped hook passed all 204 existing tests plus a new test covering 180 plan combinations. See [suite output](data/tests_scope.txt), [uniform result](data/tests0.txt) and [deferred result](data/tests4.txt).

Remaining work includes multi-region false-refusal searches on unrelated dispersive shapes, platform-specific object sizes, mixed backends and angle counts, and actual budget pressure on Windows. Forecast-only pricing cannot fix underestimated live operator storage after a backend switch. It must never replace the live limits.

## Reproduction

Use a clean detached export of the pinned #78 revision with native Linux libraries and Python assertions. Work in its tools/GHOST, with F set to the absolute path of this forecast folder. Inspect scripts before use. Each command starts a fresh Python process. Multiple specs within one command share process state and RSS high-water marks. Choose unused locations for captured output.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
python3 "$F/test_scoped.py"
python3 "$F/test_pricing.py" 4
python3 "$F/test_pricing.py" 0
python3 "$F/calibrate.py" {200,208,201,192}:.31:70:300:1:lists:guard {200,208}:.32:70:300:1:lists:plan {200,208}:.30:70:300:1:lists:guard {200,208}:.305:70:300:1:lists:guard
python3 "$F/calibrate.py" {192,200,208}:.1999:70:10:1:lists:full {192,200}:.1998:70:10:1:lists:full {192,200}:.31:30:4:7:lists:full {192,200}:.8:8:4:7:compact:full
python3 "$F/calibrate.py" {192,200,208}:.196575:70:2:1:lists:full 199:.31:70:300:1:lists:guard
python3 "$F/edge.py"
python3 "$F/stepped.py" f4:.31:70:300:1:lists:guard f4:.32:70:300:1:lists:plan f4:.1998:70:10:1:lists:full f4:.1999:70:10:1:lists:plan f4:.30:70:300:1:lists:guard f4:.34:8:300:1:lists:plan
python3 "$F/stepped.py" f4:.196575:70:2:1:lists:full f4:.1999:70:10:1:lists:full
python3 "$F/scoped.py" scoped:.196575:70:2:1:lists:full scoped:.1998:70:10:1:lists:full scoped:.1999:70:10:1:lists:plan scoped:.1895277377929688:128:2:1:lists:full:trap2 scoped:.31:70:300:1:lists:guard scoped:.32:70:300:1:lists:plan scoped:.30:70:300:1:lists:guard
python3 "$F/scoped.py" scoped:.2225508090820312:70:2:1:lists:full:bridge60
python3 "$F/scoped.py" scoped:.1999:70:10:1:lists:full scoped:.31:30:4:7:lists:full scoped:.8:8:4:7:compact:full
```

In Bash the brace lists expand in the indicated order. Each spec gives policy, GiB, segment parameter, frequency count, angle count, output format, action and optional fixture. Without a fixture the script loads rotated80 with both supplied dispersive tables. The small profiles and narrow files contain additional exploratory plan probes and can be replayed using their recorded parameters. Earlier long probes omit diagnostic arrays added for later runs. A guard intercepts the first attempted channel when admitted. A plan probe stops immediately after planning. Neither is a completed solve. The minimum array describes the candidates returned under that budget, which can change with batch size. Read the actual decisions. The summary groups identical inputs for digest checks. It does not compare unrelated requests.
