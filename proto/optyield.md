# Inverse Design with independent manufacturing tolerances

Target 86a88420, Linux Qt offscreen. The selection and application checks use the actual FREDDY window with controls set programmatically. No full GRIM window. Baseline expectation deb4b346 precedes the first application run. The four original comparisons at 64 trials were inspected before adding a separate independent trial-by-trial reconstruction at 54be6a28. The changed shortlist comparison was specified at 18340485 before exercising that sequence.

## A previously verified row can select a different stack after a new search

1. In FREDDY, start with a 261 Ω/sq sheet facing the incident wave followed by a 0.36 in constant layer, εr = μr = 1, no loss, PEC. Set the sheet range 261 to 313 by 13 Ω/sq and the thickness range 0.36 to 0.40 by 0.02 in. Use discrete 8.7, 9.45, 10.72 GHz, TM at 36° only, modeled failure fraction, −15.5 dB. Enter independent uniform ±25% sheet and ±10% thickness. Use 64 samples and seed 81107.
2. Keep best 3, analyze. Verify all retained designs with 64 samples, seed 81107, two repeats and one refinement. Close Verify. Change Keep best to 1, analyze again, then reopen Verify. Leave its previous results in place.
3. Sort by candidate number, select #2 in Verify, click Select candidate in search results and Apply Selected.

The old verified #2 is 300 Ω/sq, **0.38 in**. Selection appears to succeed and closes the dialog without a warning. The new list contains only #1. Apply uses 300 Ω/sq, **0.36 in**. This changes independently integrated failure from 21.66196% to 23.24973%. Repeated in two clean processes with identical behavior. See ibc/inverse_results.py:19–24,153–159, inverse_workflow.py:50–99 and robust_ui.py:249–261. The search identity deliberately permits Keep best changes, and the old verification dialog is reused. The missing rank leaves the existing result selection untouched. Clear the old table or verify the retained design parameters before selecting. A missing design must leave the dialog open with the selection rejected.

## Verify preselects by margin even when the requested objective is yield

Repeat the same setup at 256 samples and Keep best 5, with three yield repeats and one refinement. Inverse correctly lists 300 Ω/sq, 0.38 in first. Verification on seeds 81109, 81110 and 81111 gives this design the highest verified yield of 78.38542%. It automatically selects #3 (300 Ω/sq, 0.36 in), with 76.04167% verified yield. This row has the best worst margin at −2.55922 dB versus −2.60417 dB. Both fail the worst-case requirement. Using Select then Apply accepts #3. Sorting on Modeled yield descending, explicitly selecting the top row and applying it returns #1. All five fresh estimates and support margins agreed with the external calculations. See ibc/robust_ui.py:233–234. The default selection changes criteria. A user asking for lowest failure fraction should get highest verified yield preselected. Both clean Qt replays agreed.

## Independent rankings

All cases use a sheet over an air spacer on a conductor. At projected phase δ and wave impedance Z, the normalized admittance is Z/R − j cot δ. The peak rectangular-support reflection is at an endpoint of each tolerance axis on the first lobe. At fixed phase, reflection power as a function of conductance has only a minimum. At fixed conductance the maximum occurs at maximum squared cotangent. The independent wave recursion checked every corner against the admittance result to absolute power error below 1e−13.

The loss threshold defines a passing thickness interval at each resistance. Intersection over all requested frequencies and polarizations enforces simultaneous passage. The thickness-only case has an exact width formula. With both bounds active, integrate the width over the uniform sheet distribution and repeat integrating allowed sheet width over thickness. The two numerical results agreed within 7.85e−7 percentage points. The cases called closed, wide, tight and tm use 23° Both, 32° Both, 14° TE and 36° TM respectively. Each has 15 Cartesian designs. The exact input sets and independent rankings are in cases/optyield.json.

* Four complete robust grids matched all 60 ranks and support gaps within 7.18e−9 dB. Four Keep 1 reruns selected the same winners. The closed grid has three different optima at 0.327 in. Nominal peak favors 375 Ω/sq, rectangular support favors 345 and failure probability favors 360.
* All 138 complete yield rankings (2,070 scores) agreed exactly with independently re-evaluating the same randomized Sobol trial sets. Four Keep 1 reruns agreed. Changing the sample changes the answer even with a correct optimizer.

| Trials | Independent seed/grid pairs | Correct first row | Correct unique winner | True best among sampled ties or wins | Largest penalty in failure percentage points |
|---:|---:|---:|---:|---:|---:|
| 16 | 64 | 29 | 16 | 54 | 8.737 |
| 64 | 64 | 43 | 28 | 60 | 4.914 |
| 256 | 64 | 62 | 58 | 62 | 1.442 |
| 1024 | 64 | 64 | 64 | 64 | 0 |

Seeds 81107–81122. The first two rows were also run end-to-end in FREDDY. For the last two rows the table is the independent projection, with five full FREDDY runs at each size including the 256-trial error. This is a designed challenge, not a universal sample requirement. The unambiguous TM case at 64 trials and seed 81107 picks 300 Ω/sq, 0.36 in at 18.75% estimated failure over the 0.38 in alternative at 20.3125%. The integrated result reverses their order. Keep 1 therefore loses the true winner before Verify starts. At 16 trials the worst choice was a three-way tie on the wide grid, seed 81117, with 13.0255% instead of 4.2888% integrated failure.

The prototype in proto/optyield_pool.py pools independently scrambled full grids. It abstains on a tie or a change of winner after omitting any one scramble. Four repeats of 64 had 9 correct and 7 unresolved decisions in 16 groups. Four repeats of 256 had 15 correct and 1 unresolved. In these particular cases a single larger 1024-point Sobol set gave more definitive results at the same cost. This check costs additional full-grid scores, does not prove optimality, and should never prune a grid point. A fault reversing the ordering of sampled scores in an isolated module copy was detected.

## Reproduction

Start at the review root with the original archive and environment, and an empty out directory. All application comparisons print the pinned ibc.compute path. The independent references and the aggregation scripts do not import application code. Use the following commands.

```sh
refenv/bin/python ref/optyield.py
refenv/bin/python ref/optyield_trials.py
refenv/bin/python ref/optyield_keep.py
for plan in closed wide tight tm
do
    venv/bin/python -u proto/optyield_check.py "$plan" > "out/optyield_${plan}.log"
done
python3 proto/optyield_summary.py
python3 proto/optyield_pool.py
venv/bin/python proto/optyield_fault.py
venv/bin/python proto/optyield_ui.py tm
venv/bin/python proto/optyield_keep.py tm
```

The two Qt scripts replay the controls using a fresh process per invocation. The final diagnostic in optyield_keep.py indicates whether a requested verified row led to different applied parameters. The tested objective is defined only on the discrete frequencies and single incidence angle listed.
