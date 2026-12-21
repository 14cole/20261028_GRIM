# G2D-0036 independent review: eight-row check and localized paired repair

Reviewed evidence: `a896bcf9fb87321e90622004015672d26a7abf22` (260 of 260 hashes verified). Product baseline `9031e3af`, unmodified export. Research only.

Disposition: **approved as a research record**. The decision to keep the current solver and fallback and to make no proposal is supported. Details and limits below.

## What I ran myself (Linux x86-64, 4 cores, Python 3.13, NumPy 2.4.6, SciPy 1.17.1)

| Test | Result |
|---|---|
| Airfoil 8 GHz, 22,794 unknowns, held-out draw 777, clean main | Stock check passes at 1.04e-12. Eight-row rule picks rows 12288…12453 and reads 2.013e-11: trigger. Same rows and value as the cloud record. |
| Eight-row rule replayed over 20,000 random held-out draws on my all-row census of that operator | Today's check rejects 26.9% and accepts the damaged operator 73.1%. With the rule, 99.06% of the accepted draws are caught; overall escape 0.69%. Eight uniform fresh rows catch 1.7%. |
| Leaf selection margin on that defect | The rule looks at one leaf, chosen by the score of its fixed middle row (4.37e-12 against 8.63e-13 for the next leaf). 104 of the 178 rows in the damaged leaf would have won; 74 would not. |
| Eight-column screen on that defect, exact errors of rows 12282–12637 | 90% of the error of the bad rows sits in 28–29 adjacent columns (10954–11038). The frozen columns miss them. Over 20,000 random stratified column draws the screen nominates a bad row in 5.2% (VV) and 5.7% (HH). |
| All-row censuses, airfoil 7, 7.5, 8.5, 9 GHz (20,008–25,672 unknowns) | Zero rows over 1e-11 (max 2.22e-12). Eight-row rule: no trigger on any (max 1.24e-12). No second natural failure found. |
| My own both-channel replacement of the node-140 list (356 × 1,069) on draw 777 | All-row census afterwards: zero rows over in both channels (max 2.18e-12). Five further draws pass per channel. Product gate passes, condition 7.78e4. Storage +12,215,120 bytes, equal to the cloud figure. Replacement took 4.8 s and 4.3 s. |
| Fields after that replacement | HH identical to the G2D-0029 repaired run and 2.72e-12 from my full-size dense LU fields. VV 2.16e-12 from the unrepaired run and 3.11e-12 from the tiled fallback. |
| Recount of the cloud raw files | 17 of 29 undamaged controls pass every target; 22 committed replacements, 9 pass every dense test. Both equal the cloud counts. |

## Findings the cloud record does not state

1. Every blind case has 1,152–2,304 unknowns. The automatic solver uses dense LU below about 8,192 unknowns, so the hierarchical route was forced on all of them. Costs and field misses measured there describe a route the product does not take at that size.
2. Every replacement that fails a dense test is on a case whose undamaged control already fails (lobes0, pinch1, skew0, skew2, ring576, test24). The replacement returns the operator to its undamaged quality. It does not fix a case that was already outside the targets, and on pinch1 and skew2 it ends marginally worse than the control.
3. The simulated placement rate for the column screen (7,211 of 7,481) does not carry over to the real defect. The simulation scales a whole row of a list, which spreads error over all its columns. The real error is confined to about 29 columns.
4. At production size the cost picture differs from the small-case tables. From my G2D-0029 runs: fallback 502 s and 6,362 MiB against 155 s and 2,579 MiB for a hierarchical solve. A replacement costs about 9 s and 12 MiB. The cloud draw-777 record shows 0.45 s of ranking and probing in a 137 s solve.

## Limits of this review

- One natural failure only. Six other airfoil frequencies are clean, so I could not test localization on a second real defect or on a defect in a leaf that is not top-ranked.
- I did not run the cloud transaction code; the repair module it imports is not in the reviewed tree. Cancellation, checksum, cap and storage denials were checked by reading the raw records only.
- lobes0 and sister0 numbers were recounted from raw files, not re-solved.
- VV has no full-size dense LU reference; it is compared with the tiled fallback.
- I did not recompute backward error for the paired-repair solutions; the product gate passed.
- The row I used to locate the list (12398) is itself a quiet row (5.8e-14); the list was still identified at 98% share. That is luck of one case, not a tested property.
- My runs shared the machine, so my timings here are not benchmarks. No Windows or macOS test.

## Files

`scripts/` my harness (`census.py` with the both-channel mode, `rule.py`, `cols.py`). `results/` logs, JSON summaries and text outputs. Large arrays are not committed.
