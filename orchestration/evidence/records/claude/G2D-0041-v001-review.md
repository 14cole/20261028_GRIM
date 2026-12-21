# G2D-0041 independent review: native first-order near-panel patch on larger shapes

Reviewed evidence: cloud record at `bce895a53b194a1de9f9cabfd733fa3157fd2eb2`; patch `native-p1.patch` from `75cf5080` (sha256 `f99bd39f…`); product main `9031e3af`.

Supporting files: https://github.com/14cole/20261028_GRIM/tree/625b1717bbd5f95090be384520ae0b97627af19c/audits/claude-2026-12-20/ghost-2d-g2d-0041-review

Disposition: **approved as a research record.** The speed gain transfers to larger unseen shapes but is smaller than the cloud medians; results are bit-identical; nothing here establishes readiness to ship.

Host: Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, GCC 13.3.0. My patched near library hashes `f3c15a18…` (cloud: `04b8c1ab…` with GCC 14.2); the main library hash matches the cloud record (`38445ddc…`). Windows and macOS untested.

## 1. Cloud scores recompute

From the `main*.gz` rows with my own script (`scripts/rescore.py`, `results/rescore.txt`): all 12 cases present match the published per-case medians; three large hierarchical median −6.98%; eight memory-limited median −7.22%; leave-one-out −8.00% to −6.43%; one field digest per case. The dense notch9 rows are not in `main*.gz` and were not rescored.

## 2. My unseen larger shapes (directly executed)

Shapes defined in `scripts/big.py` (sha256 `31f1dbbf…`), none taken from the cloud panel: two asymmetric multi-lobed closed bodies, a mixed sheet/closed/coated scene, and a skew two-layer dielectric. One thread, one process at a time (no concurrent lanes), three alternating fresh-process pairs each, fixed validation draws.

| Case | Unknowns | Route | Solver base s | Solver change (range) | Whole process | Assembly | Factorization | Peak | Wins |
|---|---|---|---|---|---|---|---|---|---|
| star6k | 5,966 | dense | 56.6 | −5.98% (−6.29, −3.14) | −5.71% | −18.25% | +1.81% | −0.01% | 3/3 |
| mix9k | 8,593 | dense | 112.6 | −1.49% (−3.78, +2.11) | −1.48% | −8.54% | +4.70% | 0.00% | 2/3 |
| star10k | 10,126 | hierarchical | 50.0 | −2.73% (−2.83, +0.76) | −2.46% | −1.14% | −9.54% | +0.01% | 2/3 |
| skew12k | 12,000 | hierarchical | 75.0 | −4.56% (−12.44, −2.85) | −4.46% | −9.50% | +2.93% | −0.01% | 3/3 |

Total solver seconds 898.0 → 866.7 (−3.48%). 10 of 12 pairs faster. All 24 runs passed the built-in checks, same route within every pair, one field digest per case.

Reading: the gain is real in direction but about half the cloud's large-case median (−7.0%). On star10k the assembly stage itself barely moved (−1.14%); the measured solver gain there came mostly from a factorization difference the patch cannot cause, so that case is best read as "no clear gain". Three pairs cannot resolve effects of 1–3%.

## 3. Exactness on the larger shapes

Captured solutions on both builds and a direct dense solve of the same right-hand sides on the identical mesh (`results/analysis.txt`, `results/audit.jsonl`).

| Case | Base = patched (bitwise) | Field vs dense VV / HH | Physical backward error | Equilibrated | Columns over 1e-12 |
|---|---|---|---|---|---|
| star6k | yes | 5.9e-16 / 1.7e-15 | 4.0e-16 | 6.7e-17 | 0 |
| star10k | yes | 8.3e-13 / 6.4e-14 | 3.9e-13 | 7.0e-14 | 0 |
| mix9k | yes | 2.1e-13 / 4.2e-13 | 3.2e-14 | 2.6e-15 | 0 |
| skew12k | yes | 9.0e-11 / 3.0e-11 | 2.5e-13 | **3.28e-12** | **722 of 722** |

New inherited finding: on skew12k (condition 3.2e5, ranks 47/46) the equilibrated backward error is 2.1e-12 to 3.3e-12 on every column of both channels while the built-in gate passes and fields stay under 1e-10 (worst 9.0e-11, close to the limit). It is identical on unmodified main, so it is not caused by the patch. Against my separate method-of-fundamental-solutions reference (residual 9e-14) the physical answer agrees to 1.1e-5 (VV) and 1.6e-5 (HH), i.e. discretisation level.

## 4. The two inherited misses in the cloud record

| Case | Reproduced | Detail | Same on main |
|---|---|---|---|
| backed, 3,468 | yes | VV field 2.142e-10, 53 VV columns over 1e-10, HH 4.69e-11; backward errors 2.3e-13 / 6.2e-13 (no misses); gate passes | bit-identical |
| insert, 3,502 | yes, only with RAM-backed scratch | VV equilibrated 1.297e-12 and 1.384e-12, 256 + 105 = 361 columns over 1e-12; HH 8.6e-13; fields 5.1e-11 | bit-identical |

With disk scratch at the same budget, insert routed to the dense solver on my host and showed no miss (fields 1.1e-13). The automatic route at a fixed memory budget therefore depends on the type of scratch storage. Both misses are properties of the stock hierarchical route, not of the patch. The built-in gate does not detect either.

## 5. Fallback control (patched Python, old native library)

Four alternating pairs each, zero native calls confirmed, fields identical (`results/fb.jsonl`).

| Case | Solver change (range) | Assembly change (range) |
|---|---|---|
| star6k, 5,966 | −1.99% (−5.20, +1.48) | +1.48% (−9.92, +20.50) |
| skew2k, 2,000 | −3.04% (−4.62, +3.85) | +6.46% (−2.60, +13.84) |

The cloud's +1.71% fallback slowdown did not reproduce at the solver level; the spread is larger than the effect. A small assembly cost on small problems is possible but not established.

## Weaknesses

- Three pairs per case; my noise floor is several percent; the star10k and mix9k results are not distinguishable from zero.
- One host, one compiler (GCC 13.3, not the cloud's 14.2); no Windows or macOS run.
- Far-integration cost shares and whole-tile reuse were not profiled by me; I neither confirm nor dispute the cloud's profile shares or its recommendation to skip a whole-tile cache.
- The cloud's timings ran four lanes at once on a four-CPU quota; mine ran one at a time. The size of my gains being smaller may reflect that, the shapes, or the compiler; I did not separate these.
- Largest case 12,000 unknowns; the cloud's 15,263 case was not rerun.
- The skew12k backward-error miss was observed with one validation draw and one frequency.
- The patch has no release manifest, no Windows build and no fallback replication; this is research transfer, not readiness to ship.
