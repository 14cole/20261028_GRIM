# PR 78 · Forecast retained results per planned backend

G2D-0008 v2, Linux x86-64, 20 December 2026. Four shared CPU cores, approximately 15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. One assembly and BLAS thread. The public API used Automatic, global mesh, two frequency-dependent material tables and the rotated80 input. Times overlap other jobs. Use call counts, field digests and budget boundaries to assess the change.

[Baseline](https://github.com/14cole/20261028_GRIM/commit/dfc321fc1dafb4635f6fae5e9e69f9a7ba742111) · [Candidate](https://github.com/14cole/20261028_GRIM/commit/d946ee125c5bda8de9567f71be65a50e74af705a) · [Prior independent audit](https://github.com/14cole/20261028_GRIM/blob/780ce47b15cdb10409c75cf107c9488151ad5fd5/orchestration/evidence/records/claude/G2D-0008-v001-review.md)

## What changed

Accumulate each plan once. Keep 96 KiB for dense metadata, allow 160 KiB for tiles and 192 KiB for hierarchical compression. Keep the separate output cost, equal merge workspace, measured live charges and hard limits. At one angle in ordinary output this changes a hierarchical pair from 99,600 to 197,904 bytes. Ten frequencies in the reference case produced nine retained pairs of 168,135 to 206,095 bytes before the last solve. The allowances estimate typical cumulative costs. Individual pairs can be larger.

[Planning and control rows](planning.csv) · [Dense audits](audits.csv)

- 300 frequencies, one angle, segment property 70, 0.30 GiB. The baseline planner finished 300 plans in 26.44 s. We stopped that control before solving. The prior reviewer recorded 542 calls and a late refusal after 1,386 s. The correction refused on plan 283 at 0.8903 GHz after 22.47 s and again at 32.80 s in a separate harness check. Both had zero calls. A 0.31 or 0.32 GiB budget admitted all plans. Completion of those two long sweeps was not tested.
- Eleven matched controls had six successes, one early refusal and four late refusals on each tree. All six successes passed the existing gate. Their 86,724 complex outputs matched byte for byte. The four late cases hit live compressed storage limits. The ordinary 40-frequency cases at 0.342, 0.344 and 0.346 GiB made 104, 108 and 113 calls. Initial dense allocation failures led to compressed retries here. The 16-frequency compact case at 0.311 GiB stopped after 17 calls. An estimate cannot predict all retries. These observations do not establish absence of false refusals on other inputs.
- Seven independent recovery scenarios injected failure before the final TM solve, requiring exactly eight visits for three frequencies. Every field digest matched the previous revision. Dense LU on each mesh checked all rows of 15,162 columns. Worst physical and equilibrated errors were 4.54e-15 and 4.31e-13. The maximum complex field error was 5.24e-12 of channel peak. No sample was below −80 dB. No new physical discretization or convergence claim.

## Reproduction

Use a clean checkout at each SHA with the project dependencies. The probes require Linux, a working native library and Python assertions. Review the local scripts before running. Set KIT to this directory's absolute path and start in the tested tree's tools/GHOST. Both probes leave the checkout unchanged with bytecode disabled.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
python3 "$KIT/preflight.py" test:.30:70:300:1:lists:guard
python3 "$KIT/preflight.py" test:.31:70:300:1:lists:plan test:.32:70:300:1:lists:plan
python3 "$KIT/preflight.py" test:.315:30:20:1:lists:full test:.311:28:16:361:compact:full test:.31:20:12:1:lists:full test:.8:8:40:361:lists:full
python3 "$KIT/preflight.py" test:.346:14:40:361:lists:full test:.32:14:40:361:compact:full test:.342:14:40:361:lists:full test:.344:14:40:361:lists:full test:.37:14:40:361:lists:full test:.30:70:10:1:lists:full test:.34:8:300:1:lists:full
for scene in rotated80 bridge60 sheet40 trap2 foil coat128 coat256
do
  python3 "$KIT/audit.py" "$scene"
done
```

The spec fields are label, GiB, segment property, number of frequencies, azimuth count, sample representation and action. The script takes prefixes of the exact lists in inputs.json. Use plan to stop after preflight, guard to stop at the first attempted channel if the forecast passes, or full to solve. The stored baseline 300-point planner used plan. Stopped is a harness boundary. The final prior estimate is the charge just before the last attempted plan, excluding the equal merge reserve. Measured bytes cover prior completed pairs only through the last attempted solve. A partial run need not reach the same frequency in the two columns. RSS in MiB is the process high-water mark and can carry over across specs in one invocation. Calls include failed attempts. Rerun cases individually for isolated resource measurements.
