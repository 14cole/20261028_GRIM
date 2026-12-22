# G2D-0060 · Opus · Frozen plan

Written before any paired timing of the revision and before the revision had run on any of the five new shapes.
The 0055 candidate, its timings and its failed stop rule stay as published at `fb92b323`.

Stock: `9031e3af`. Revision, on top of stock:

```
03af3da6bf5ed9ee3506def8766887f1cb7ae2ac7a5f53758ad146d57b42803d  nested.py
64fa7f2c42a67db6e895f7a1e1dec73b1b3e325d0e41131b9d9a7f9dd685789d  hmatrix.patch
```

## What changed from the 0055 candidate

1. **Bounded return.** A numerical rejection or a storage refusal of the nested operator releases it and runs stock's sampled assembly
   once. That outcome then stands. Integrity failures and cancellation propagate at once. A rejected solve also rebuilds with stock
   sampling. In 0055 a wave expansion out of range during construction was not caught at all; now it returns too.
2. **Noise floor.** Lists are still cut 10 times below stock's limit, but never below 2e-12 of the list's own norm, and never above stock's limit.
3. **Compact near blocks.** Leaf pairs that stock would compress but the wave rule keeps exact are stored as low rank, computed from
   their exact coefficients. No extra queries.
4. **Workspace reservations** for skeletons and couplings, and freed heap is returned after assembly.

Development shapes: foil, insert, nestle, strips, whorl and the 12,800-unknown circle. Floors 1e-12 and 2e-12 were both tried on foil,
insert and nestle; fields did not change, 2e-12 stored less.

## Runs

| Set | Cases (shape:panel scale:frequency scale) | Method |
|---|---|---|
| Seven frozen cases | insert:16:2.5 loose:14:2.5 strips:22:4 foil:14:1 whorl:17:2.5 ember:8.2:2 nestle:11:2.5 | Automatic, 4 threads, three alternating pairs, one process at a time |
| Nine far-cost checks | nestle:5.5:1.5 strips:16:3 insert:12:2 ember:6:1.5 foil:9.6:1 whorl:12:2 notch:13.5:3 magnet:13:3 loose:10:2 | Compressed path, 1 thread, four pinned lanes, three alternating pairs |
| Held out, large | sliver:4.2:2 blades:3.3:2 onion:5.2:2 comb:11.5:3 disc:4.1:2 | As the seven cases |
| Held out, small | the same five at scale 1 | Field against dense |
| Matched accuracy, separate | insert:16:2.5 nestle:11:2.5 against stock with 3x tighter tolerance | As the seven cases |
| Panel | the 21 shapes of 0055 | Field against dense |
| All rows, all columns | insert:12:2 nestle:5.5:1.5 whorl:12:2 foil:9.6:1 sliver:3:1.5 disc:3:1.5 | Physical and equilibrated backward error |
| Physical | circles including the failing one, reciprocity, power balance | Against series or identity |
| Failure modes | `scripts/test_return.py`, 13 tests, and the 21 existing 2D modules | |

All runs use 361 angles with VV and HH except the bistatic physical checks.

## Decision rule

*Ready for integration review* needs all of these. Anything else is reported as a miss.

- No system fails that stock solves.
- Every field error at most 1e-10 and every backward error at most 1e-12. Stock's own misses are listed beside them.
- Median wall at least 15% lower over the seven cases, and no case more than 5% slower.
- Median peak memory at most 5% higher and no case more than 10% higher, on the seven and on the held-out shapes.

The original stop rule, far construction at most 40% of stock, is measured again and stays a recorded negative if any case exceeds it.
No constant changes after a held-out result.
