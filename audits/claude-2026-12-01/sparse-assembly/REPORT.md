# Can Compressed evaluate fewer panel interactions while building its matrix?

Reviewed: `codex/ghost-general-geometry-speed-2026-11-30` at `33e30a5`. Main under test: `394f782`, unchanged. My plan and criteria (`PLAN.md`, commit `e330ee3`) were committed before I opened Codex's report or archive.

## Decisions

1. **Close this route.** My own construction saved 4–9% of complete-job time against a 20% bar I set in advance, and it evaluated more panel pairs than shipping, not fewer.
2. **It fails on the mixed-material fixture, and shipping's check does not see the failure.** Shipping's sampled-row gate accepted operators containing 2 to 8 blocks beyond the release limit, the worst by 86×.
3. **GHOST cannot detect these failures cheaply.** The errors sit in a few rows of a block. A check that reads one or two rows per block misses them; a check that reads most rows costs as much as building the block.
4. **Shipping itself was clean.** Every far block of every shipping operator I checked exhaustively was within its limit (worst 0.27 of the limit).

## What I built

Shipping builds each far block by sampling whole rows and columns of it. My candidate (`nested.py`) chooses a small set of "skeleton" unknowns per cluster, bottom-up through shipping's own tree, and then evaluates only skeleton-by-skeleton coefficients above the leaves. Near blocks, sample rows, stored format, the 1e-12 tolerance, the 1e-11 gate, the inverse and the solve are shipping's. A block that fails a check against shipping's exact sample rows is rebuilt by shipping's method, and that cost is charged to the candidate. It is installed by monkeypatch from the research directory.

Settings were tuned on operator error only, never on fields. Results below use the best setting I found (more far-field representatives, tighter skeleton threshold).

## Fixtures

- **`mixed`** (new): asymmetric notched conductor, two-material lossy coating over part of it with a seam and two junctions, and a detached dielectric bar 0.5 mm from the coating. 12 GHz (7,014 unknowns) and 24 GHz (13,938).
- **`plain`** (control): convex five-sided conductor, 12,874 unknowns.
- **Codex's two-shell coated body**, 10 GHz, 4,416 unknowns, geometry from their archive.

All runs: 180 angles, both polarizations, 4 threads, fresh process, linear elements on a fixed mesh unless stated.

## Complete-job time and memory

Median of three alternating fresh runs (range in brackets).

| Case | Unknowns | Shipping wall s | Candidate wall s | Change | Shipping peak MiB | Candidate peak MiB |
|---|---|---|---|---|---|---|
| mixed, 24 GHz | 13,938 | 100.8 [97.7–106.9] | 96.6 [95.3–101.1] | −4% | 2,118 | 1,859 |
| mixed, 12 GHz | 7,014 | 45.5 [43.4–52.0] | 43.2 [42.3–61.5] | −5% | 980 | 897 |
| plain | 12,874 | 84.4 [84.0–89.7] | 78.4 [76.0–79.5] | −7% | 1,711 | 1,630 |
| two shells | 4,416 | 20.7 [20.5–21.1] | 18.8 [18.8–19.1] | −9% | 668 | 594 |

The ranges overlap on both `mixed` rows. None reaches 20%.

## What was actually evaluated

| Case | | Coefficients | of which far | Panel pairs touched | Blocks rebuilt |
|---|---|---|---|---|---|
| mixed, 24 GHz | shipping | 54.6 M | 41.5 M | 52.4 M | — |
| | candidate | 45.3 M | 32.2 M | 65.8 M | 6 of 246 |
| plain | shipping | 32.1 M | 23.7 M | 55.7 M | — |
| | candidate | 29.0 M | 20.6 M | 65.9 M | 0 |
| two shells | shipping | 11.9 M | 7.4 M | 7.6 M | — |
| | candidate | 12.3 M | 7.8 M | 13.2 M | 0 |

- **Fewer coefficients, more panel pairs.** Skeleton unknowns are scattered, so each coefficient needs its own panel pairs. Shipping's contiguous rows and columns share them. The coupling step cost about 6× more time per coefficient than shipping's far phase.
- **The leaves dominate.** Interaction lists on these bodies are 4 to 10 clusters wide, so picking a leaf's skeleton already costs most of what shipping spends on that leaf. Above the leaves the candidate is cheap, but little work was there to save.
- **Far-phase time on `mixed` at 24 GHz:** shipping 57 s; candidate 34 + 11 + 10 s (skeletons, coupling, rebuilt blocks).
- "Panel pairs touched" is the product of distinct panels behind the rows and columns of each query. It counts pairs per query, not per wavenumber.

## Where it fails

Every far block compared with exact coefficients, all rows and all columns. "Bad" means the worst row-sum error exceeds shipping's release limit (1e-11 of the operator norm).

| Operator | Bad blocks | Worst block / limit | Shipping's gate reading | Gate verdict |
|---|---|---|---|---|
| shipping, mixed 24 GHz | 0 of 246 | 0.19 | 2.1e-12 | pass |
| candidate, first setting | 8 | 86 | 9.4e-12 | pass |
| candidate, more representatives, strict check | 1 | 1.1 | 2.6e-12 | pass (47 blocks rebuilt) |
| candidate, best setting | 2 | 18 | 3.0e-12 | pass (6 rebuilt) |
| candidate, mixed 12 GHz | 2 of 118 | 2.6 | 2.2e-12 | pass |
| candidate, plain | 0 of 249 | 0.27 | 3.3e-12 | pass |
| candidate, two shells | 0 of 54 | 0.28 | 2.1e-12 | pass |

- **Misses occurred only on `mixed`**, at the two tree levels above the leaves. In the worst blocks the worst row was about 20× the mean row.
- **Codex's coated body did not fail** with my construction: no bad block, fields within 2.9e-11 of shipping.
- **Fields barely moved on fixed meshes.** Candidate and shipping agree to 5.1e-10 or better on all four cases, even with bad blocks present. Against the reference on `mixed` at 24 GHz both are 6.7e-5 (TE) and 6.0e-5 (TM) wrong, identical to four digits.
- **Under Automatic the difference was larger.** Automatic chose third order with 3,501 then 5,247 unknowns. Candidate and shipping differed by 8.5e-7 (TE) and 1.9e-6 (TM), above my 1e-8 "same answer" line. Both were within 1.0e-5 of the reference. Time was 47.0 s against 50.9 s (one run each), and the candidate evaluated more coefficients (14.9 M against 13.5 M at the final mesh). I did not check those operators exhaustively.

Reference for `mixed` at 24 GHz: shipping dense third order on my rule mesh; a coarser rule mesh agrees to 3.1e-7 and my Nyström solver to 2.3e-8.

## Can the failures be detected cheaply?

Fault injection on `mixed` at 12 GHz: random error added to one far block, sized in multiples of that block's tolerance.

| Error placed on | Size | Sampled-row gate | Outcome |
|---|---|---|---|
| one row | 10 to 10,000× | unchanged, pass | published; field moved up to 1.4e-9 |
| all rows | 10× | 8.5e-12, pass | published |
| all rows | 100× and more | reject | shipping fell back to its tile operator and solved correctly |

- **Spread errors are caught, and the fallback works.**
- **Row-concentrated errors are not caught** unless the sampled row happens to be hit. Shipping samples one row per leaf, so a leaf-level block has one checked row in about 110.
- **Shipping's own builder avoids this** because it evaluates whole rows and columns of each block and probes fresh ones until they agree. Skipping those evaluations is what removes the protection.
- Catching a one-row error needs most rows of the block evaluated, which is the cost the candidate was meant to avoid. That is well over my 5% limit for "cheap".

Caveat: the fault counter is not thread-safe, so some runs injected two or three faults instead of one. The records list each one.

## Against the plan's criteria

| Criterion | Result |
|---|---|
| At least 20% lower wall time on `mixed`, larger size | 4% — not met |
| No more than 5% slower on `plain` | 7% faster — met |
| Peak memory not more than 10% higher | 5–12% lower — met |
| Field difference at most 1e-8 on the same mesh | met on fixed meshes; not met under Automatic (1.9e-6) |
| No missed bad block | not met on `mixed` |
| Cheap detector | none found |

The plan's Amdahl clause assumed a 3× cut in far coefficients. I reached 1.3×, so the negative result rests on measured time and on the misses, not on that clause.

## Limits

- One construction, in Python around shipping's native integrator. A native version would remove some overhead from the 11 s coupling step but not the extra panel pairs or the misses.
- An analytic proxy-surface construction would be rigorous. I did not build it: at 1e-12 it must represent every incoming wave for every material wavenumber, and I estimate its ranks at several times shipping's 25–35. That is an estimate, not a measurement.
- Loosening shipping's 1e-12 tolerance would reduce far work for both methods. It changes policy and I did not test it.
- Three geometries, up to 14,000 unknowns. Lists get relatively narrower on much larger bodies, where the balance could differ.
- Exhaustive checks were run on fixed linear meshes only.
- Shared 4-core Linux host, 15 GiB; a container restart interrupted the run set once and it was resumed. Windows and a 32 GB desktop are untested.

## Reproduce

```bash
cd audits/claude-2026-12-01/sparse-assembly
export GRIM_ROOT=<export of main 394f782>
bash run_all.sh && python score.py        # results/, results/score.json; about 70 minutes
# earlier settings: results/b_*, d1, d2, d3, e_* (commands in the report's history: job.py <mode> mixed <GHz> 40 fixed 4 <out> exhaustive)
```
