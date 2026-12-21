# Repeating the paired benchmark and the detection experiment

Use the [same inputs and setup](../REPRODUCE.md) in a fresh Linux environment. The original archive remains immutable at [31ff5cd9](https://github.com/14cole/20261028_GRIM/tree/31ff5cd97f8cc70140a43b92581e10a445a9a892). This addendum preserves every original file. Use the followup folder at the revision containing this note. The first pair was measured as part of the original experiment. This addendum includes the next two pairs and an independent diagnostic run after timing. All numbers are Linux process measurements.

## Timings

Record one solve in each fresh Python process, with no simultaneous heavy jobs. Linux peak RSS is from getrusage. The wall clock includes the solver call, without setup of geometry or the later comparisons. The HH-only timing hook includes writing small diagnostic records. The paired hook includes additional checking and a second replacement. The hook times overlap matrix assembly. The two research implementations differ in both checking and replacement. Their difference does not isolate the cost of one additional channel.

Set H to the absolute root of this evidence archive. B, K, L, Q, P and TMPDIR are as in the original method. R holds the prior full-size field arrays and matching JSON controls described there. Use scratch paths distinct from the evidence. Reproducing the first pair from scratch requires separate timing from generating these references.

```bash
set -eu
cd "$K"
source src/env.sh "$B"
export PYTHONPATH="$H/scripts:$PYTHONPATH:$Q/scripts"
export OUT=$(mktemp -d)
for arm in paired1 single1 single2 paired2 paired3 single3; do
  if [[ "$arm" == single* ]]; then
    export V=$(mktemp -d)
    "$P" -B "$L/scripts/salvage.py" repair
    cmp "$V/air-repair.npy" "$R/air-repair.npy"
    cp "$V/air-repair.json" "$OUT/$arm.json"
  else
    "$P" -B "$H/scripts/paired.py" "$OUT/$arm.json" "$R" 4
  fi
done
for key in offset magnetic lossy oval petal air; do
  "$P" -B "$H/followup/probe.py" "$key" "$OUT/probe-$key.json"
done
```

A byte comparison assumes identical libraries, hardware and builds. Inspect numerical errors before drawing conclusions on a different system.

## Eight-row diagnostic

[Source before testing](https://github.com/14cole/20261028_GRIM/blob/e122bf65fb0a29d19544a0083009f81ea8bffe7b/followup/probe.py). The scope here is the **already known** localized airfoil failure and five unaltered controls. The idea was motivated by the original calibration maxima, so the airfoil is a retrospective test. The diagnostic reads no census, reference fields, known row IDs or preselected list numbers.

1. Recompute the existing physical and scaled error of each calibration row, reusing its exact values. Check both maxima against the solver. Take the leaf containing the largest error across both scores and both polarizations.
2. Run the normal validation sample with a preselected passing draw (777). This diagnostic addresses defects the draw missed. Never retry a rejected draw. The normal check must pass before proceeding.
3. Exclude every calibration and holdout position. Divide the selected leaf's remaining positions into eight equal-count bins, allowing the sizes to differ by one. Use one random position per bin, seed 34001. Fetch every column through the paired coefficient oracle. Evaluate the same two errors as the normal check, including the oracle tails. The threshold stays at 1e−11.
4. Log the result and stop before factorization. No repair, fallback, field result or acceptance decision follows this test. The diagnostic repeats the validation arithmetic for selection and has no production resource integration. The original sample need only retain its per-row scores in a future experiment.

For the retrospective airfoil only, intersect the queried positions with the previously computed census of violating rows. Given that census, a fixed passing sample and leaf, the probability of missing every defect is the product of clean fractions in the eight bins. Compare this with eight uniformly selected fresh rows from the entire matrix without replacement. Neither calculation estimates the probability of identifying the correct leaf on a new problem. A defect in a different leaf can be missed completely, even if it is large. Generating a challenge outside the chosen leaf and away from calibration and holdout positions is a simple counterexample. No claim of exhaustive certification is made.

## Verification

From the archive root run `python3 -IB verify.py` and `python3 -IB followup/check.py`. Each verifies its own inventory. The second checker ties every timing digest to the corresponding first pair, requires the same ranks and counts, checks the gates and compares the selected diagnostic outcomes with the census. The offline checks cover compact records and cannot reconstitute a full electromagnetic solution.
