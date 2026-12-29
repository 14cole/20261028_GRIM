# T11 extension

This supplements the earlier 148 mutations. Use the same restored test copy and environment as cases/t11_plan.md. Original mixture and stack witnesses are in cases/t11.json and cases/t2.json. Additional harmonic and Maxwell–Garnett cases were committed before the first comparison at 397260ed.

```
refenv/bin/python ref/t11extra.py
venv/bin/python proto/t11extra.py mix
venv/bin/python proto/t11extra.py search
venv/bin/python proto/t11extra_cross.py mix
venv/bin/python proto/t11extra_replay.py
venv/bin/python proto/t11extra_cross.py 9
```

The first pass applied arithmetic substitutions across _combine_columns, plus reversed recipe shares in the logarithmic and cube-root paths and a changed inclusion denominator. It ran six test_mixing tests and four test_particle_shape.MaxwellGarnett tests. Every survivor was rechecked with test_particle_shape.Recipes.test_shape_changes_only_the_particle_rules. Of 23 mutations, 19 were detected. Two remaining edits merely negate an imaginary zero. Two reverse fractions and can change a pass to a miss or vice versa.

- **mix 20, compute.py:493.** Reversing fractions in the logarithmic mean at 10.45 GHz, 0.298 in, produced −9.10329 dB instead of −36.58983 dB.
- **mix 21, compute.py:507–508.** Reversing fractions in the Looyenga mean at 5.71 GHz, 0.126 in, produced −14.59279 dB instead of −4.59430 dB.

Both witnesses use 63% and 37% shares with (ε, μ) equal to (2.8−0.047i, 1.01−0.03i) and (14.41−4.1i, 3.2−1.1i). A guard test should blend distinct ingredients in unequal positive fractions, check both constitutive values by direct formula, and compare PEC reflection. Neither a pure ingredient nor a blend of identical ingredients can catch an order reversal.

The search pass ran the two test_worst_case.Pages tests and Search methods for zero tolerances, active tolerances and the whole grid. These caught all four arithmetic changes. The eight edits to starts, step sizes and stopping rules survived those five tests. The first four-witness comparison used S3, M1, M2 and M4. The separate replay covers the original 14 shared-scale designs. In cases/t11extra_results.jsonl the field delta is the largest absolute change on the first witness set. The replay array holds each extended result. Compare the mutated value to the unmodified search to isolate mutation sensitivity. The independent maximum may already differ substantially from the unmodified search. Surviving a selected subset does not imply surviving the entire suite.

Only search 9 changed a T2 witness by more than 0.1 dB. Increasing LAST_STEP from 1/64 to 1/8 (worst_case.py:25) moved M0 from −0.00026915 to −0.16410106 dB, against the exact 0 dB. The remaining seven moved any of the 14 shared-scale cases by at most 0.01346 dB.
Search 9 survived the extra 24-stack dense-grid comparison too. Combined 183 edits, 159 caught, 24 survivors, seven >0.1 dB on these witnesses.

Selector audit. Searched the restored suites for logarithmic, Lichtenecker, Looyenga, log, cube root, MIX_RULES, rule_norm, mix_rule_var, combine_mix, mix_material_tables and run_mix_search. All three loops over MIX_RULES were in the original 11 tests (test_mixing.py:58,67 and test_particle_shape.py:207). The only other explicit Looyenga selector was test_particle_shape.Recipes.test_advisories at line 221, which checks warning text. Fixed numerical selectors elsewhere used different rules. No additional direct logarithmic or Looyenga calculation test was located. This source search cannot rule out indirect GUI paths.
Both order reversals also survived the warning test, bringing their individual scope to 12 tests. Reproduce with `venv/bin/python proto/t11extra_cross.py advisories`.
