# Regrouping as a recovery when Compressed stalls: independent check

> **Correction (added later the same day).** This study did not run on main `5d39208` as stated below. It ran on my branch's
> working copy, whose `tools/GHOST` equals main at `95f8719` (2026-11-27), 77 commits older. Codex has reproduced the stall and
> the regrouping results on a true `5d39208` export; timings, memory figures and Automatic behaviour here belong to the older
> tree. My harness `tol.py` also kept failed operators alive, so the "Automatic fails at 6 GiB" observation is withdrawn.
> See `audits/claude-2026-12-04/certified-retry/`.


**Recommendation: restrict it to cases where Dense cannot fit. Do not adopt it as the general first retry.**

- It is **safe**: none of three ill-conditioned cases turned into a publication, and every published field matches
  same-mesh Dense to 2.4e-12 or better.
- It is **not reliable**: I have a stalled case it does not recover (my 20:1 conductor strip tilted by 30 degrees), and a
  case where it turns a working solve into a stall (the same strip untilted).
- It **does make an otherwise unavailable solve possible**: at a 4 GiB grant on the 15,999-unknown pentagon, Dense is
  refused, shipped Automatic fails, and the regrouped run publishes at 3.1 GiB peak.

Baseline main `5d39208`. Plan and criteria committed before I opened Codex's README or results (`aca0a19`, `PLAN.md`).
Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows, macOS or 32 GB machine.
Product tree unchanged. `regroup.py` applies Codex's `order_only.py` rule (30 degrees, cluster ordering only) unchanged;
on Codex's 15 GHz input my copy and theirs give bit-identical fields (2.98e-13 TE, 4.27e-13 TM against their Dense).

All runs: fixed P1 meshes at about 10 panels per wavelength, 180 monostatic angles, both polarizations, each in a fresh
process. Error is max over angles of |F - F_ref| / max|F_ref| against same-mesh Dense. Peak is process-tree RSS sampled
every 50 ms. Full table `results/score.txt`; fields `results/*.npz`.

## 1. Does the 30-degree rule recover stalls?

| Fixture | Unknowns | Stock Compressed | Regrouped 30 | TE / TM error | Dense |
|---|---:|---|---|---|---|
| Conductor pentagon, 250 GHz | 8,000 | stalled | **published** | 3.1e-13 / 4.2e-13 | published |
| Conductor pentagon, 500 GHz (my original failure) | 15,999 | stalled | **published** | 4.6e-13 / 4.7e-13 | published |
| 20:1 strip tilted -30 deg, 228 GHz | 8,000 | stalled | **published** | 6.8e-14 / 9.7e-14 | published |
| **20:1 strip tilted +30 deg, 228 GHz** | 8,000 | stalled | **stalled** | - | published |
| 20:1 strip, untilted | 8,000 | published | **stalled** | - | published |
| Chevron (concave), 123 GHz | 10,000 | published | published | 2.4e-12 / 1.4e-12 | published |
| Conductor pentagon, 62.5 GHz | 8,000 | published | published | 2.9e-13 / 1.4e-13 | published |
| Lossy dielectric pentagon, 94 GHz | 12,000 | published | published | 7.5e-13 / 4.0e-13 | published |

Three of four stalls recovered. "Stalled" is always the same message, `Compressed GMRES did not converge within its cap`.
Condition estimates on every published run equal Dense's to three digits (495 to 4.2e3); residuals 6e-16 to 1.7e-13.

Side check, rule not changed: other ordering angles on the two original failures.

| Angle | 8,000 pentagon | 15,999 pentagon |
|---:|---|---|
| 15 | published (83 s, twice as slow) | stalled |
| 30 | published | published |
| 45 | published | published |
| 60 | published | published |
| 90 | stalled | stalled |

So the stall depends on how the body lies across the split axis, in both directions. Thirty degrees is a good guess for the
pentagon, not a property of the method. This agrees with Codex's localization of the amplification to the step that combines
large subtrees of the approximate inverse: the regrouping changes which subtrees are combined, it does not remove the cause.

## 2. Refusals

| Fixture | Dense | Stock Compressed | Regrouped 30 |
|---|---|---|---|
| Nested two-material pentagon, 18 GHz (2,402 unknowns) | refused, condition 1.13e6 | refused, 1.13e6 | refused, 1.13e6 |
| Same, 24 GHz | refused, 1.61e6 | refused, 1.61e6 | refused, 1.61e6 |
| Conductor pentagon with thin lossy coat, 65 GHz (8,997 unknowns) | refused, 5.74e7 | refused, 5.74e7 | refused, 5.74e7 |

No justified refusal became a publication. The 18 GHz case sits 13% above the gate, so a slightly different estimate could
have slipped under it; it did not, the three estimates agree to six digits. Deviation from the plan: my listed 11 to 14 GHz
candidates all passed Dense's gate (condition 5.9e5 to 8.2e5), so I extended the same fixture to 18 and 24 GHz, chosen from
Dense results alone. The coated body was meant as a large test case and turned out ill-conditioned, so it is a third refusal.

## 3. Cost of recovery (fresh processes)

15,999-unknown pentagon, 13 GiB grant:

| Path | Wall s | Peak GiB | Result |
|---|---:|---:|---|
| Failed stock attempt, then regrouped retry | 195 + 223 = 418 | 3.5 | published |
| Shipped Automatic (hierarchical attempt, then Dense) | 427 | 10.5 | published |
| Dense from the outset | 169 | 12.0 | published |

8,000-unknown pentagon, 13 GiB: failed stock then regrouped 43 + 44 = 87 s at 1.2 GiB; Automatic picks Dense from the start,
34 s at 3.2 GiB.

Smaller grants on the 15,999 case:

| Grant | Dense explicit | Shipped Automatic | Stock Compressed | Regrouped 30 |
|---|---|---|---|---|
| 6 GiB | published, 243 s, 4.5 GiB | **failed** after 259 s ("Dense disk residual workspace no longer fits the remaining solve RAM budget") | stalled, 194 s | published, 223 s, 3.5 GiB |
| 4 GiB | refused at entry (4.38 GiB needed) | **failed** after 164 s (stall; Dense retry does not fit) | not run | **published, 299 s, 3.1 GiB**, 4.6e-13 / 4.5e-13 |

- When Dense fits, a regrouped retry costs about the same time as the Dense fallback and a third of the memory, but it can
  fail again, and then a Dense fallback would be a third attempt.
- At 4 GiB the regrouped retry is the only path that produced an answer.
- Separate observation at 6 GiB: Automatic loses a solve that explicit Dense completes. After the failed hierarchical
  attempt the Dense fallback no longer fits.

## Recommendation in detail

1. **When Dense is admitted, fall back to Dense directly** after this failure. It is the reliable path. Better still, skip
   the wasted attempt: the stall is detected only after 43 s (8,000) to 195 s (15,999).
2. **When Dense is not admitted, try one regrouped build before refusing.** The alternative is no answer, the retry is
   safe under the existing gates, and it worked at 4 GiB here. Say in the run record that the grouping was changed.
3. **Do not treat 30 degrees as a fix.** One of four stalls was not recovered and 15 degrees fails at 15,999 unknowns. The
   cause is in the approximate inverse; that is where a real fix belongs.
4. **Look at Automatic at 6 GiB** (failed attempt leaves too little for the Dense fallback that would have fit alone).

Against my plan's decision rule: "adopt" needed every stalled fixture recovered (not met); "close" needed it unsafe or
both unrecovered and fragile. It is safe, partly fragile, and useful where Dense cannot run, so "restrict".

## Limits

- All stalls here are closed conductors at 10 panels per wavelength, 8,000 to 16,000 unknowns. No stalled dielectric or
  coated case was found; the coated body refused on conditioning before the question arose.
- One host, 4 cores, single runs. Recovery times add two separate processes; an in-process retry could reuse geometry
  set-up and would be somewhat cheaper.
- "Dense cannot fit" was produced by lowering the grant, not by a problem too large for the machine.
- Nothing above 15,999 unknowns, because the Dense reference must fit in 15 GiB.

## Reproduce

```sh
cd audits/claude-2026-12-04/regroup-recovery
R=$(git rev-parse --show-toplevel)
python shapes.py chevron 10000 results/chevron10000.geo; python shapes.py strip 8000 results/strip8000.geo
python shapes.py coated 3000 results/coated3000.geo
python rotate_geo.py results/strip8000.geo 30 results/strip8000_p30.geo; python rotate_geo.py results/strip8000.geo -30 results/strip8000_m30.geo
python ../../claude-2026-12-03/poly-spool-accounting/nested.py 800 400 results/nested1200.geo
R=$R bash run_main.sh > results/run_main.txt; R=$R bash run_more.sh > results/run_more.txt; python score.py > results/score.txt
# the unrecovered stall on its own:
python regroup.py --root $R --geo results/strip8000_p30.geo --freq 228.41 --budget 13 --out results/strip_p30_regroup30
# the 4 GiB case:
python measure.py results/m_pec16k_4g_regroup30.json python regroup.py --root $R --geo results/pec16000.geo --freq 500 --budget 4 --out results/pec16k_4g_regroup30
```
