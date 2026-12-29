T11. In the restored copy 148 single-site mutations across compute.py, inverse_kernel.py and impedance_rows.py produced 131 failures in the corresponding numerical suites and five further failures in targeted cross-checks. Twelve survived. Four changed PEC reflection by over 0.1 dB, all in standalone scalar APIs. No call sites found on FREDDY's GUI paths. These are test gaps, not faults observed in the unmodified software.

|ID|Change|Reference → mutant (dB)|Witness|
|---|---|---|---|
|core 115|compute.py:1297, +bi → −bi|−10.19448 → +10.19448|T4 M 45° TE|
|core 116|compute.py:1337, +b×di → −b×di|−13.85648 → +13.98250|T5 two-layer TE at both quadrature indices 0|
|core 117|compute.py:1337, b×di ×1.02|−13.85648 → −14.25564|same|
|core 118|compute.py:1295, thickness ×1.01|−8.99302 → −9.27682|T4 M 60° TE|

The other eight showed no >0.1 dB change in the selected witnesses. Baselines passed 17 stack solver tests, 8 grid/studies tests and 14 row tests. Five inverted tolerance scales initially survived, then failed in test_worst_case or the full scoring comparison of test_inverse_design. Counts apply to selected tests, not the whole repository. Inspect cases/t11_results.jsonl for exact edits, killing test and witness values. Expectations 778aa6a5 plus the prior T4 and T5 references.

Use a fresh out/t11 folder. Reproduce from the review root with the prescribed environment.

```
mkdir -p out/t11
cp -r src out/t11/src
cp -r sealed/freddy_tests out/t11/src/tools/FREDDY/tests
refenv/bin/python ref/t11.py
venv/bin/python proto/t11.py core grid row > out/t11/first-pass
venv/bin/python proto/t11_cross.py
venv/bin/python proto/t11_cross.py grid
venv/bin/python proto/t11_witness.py out/t11/first-pass
```

The driver swaps one compiled function body or module parameter in the test copy, restoring it after each mutation. Changing ROW_TOLERANCE at runtime leaves the bound default argument intact. A failing test or error kills the mutant. The first killing test may vary with test timing. Optional mix and search suites are excluded from the reported run. The scalar witness adapters preserve the T4 physical inputs with 1.03, 0.93, 1.08 thickness, ε and μ factors, dividing out these factors from the nominal data first. Core uses every fifteenth row. Grid uses 1.06 thickness scaling on the linear-mixture examples. Row witnesses compare a 0.51 in lossy slab across 2–32 GHz. A surviving mutation can affect other inputs even when this screen shows zero change.
