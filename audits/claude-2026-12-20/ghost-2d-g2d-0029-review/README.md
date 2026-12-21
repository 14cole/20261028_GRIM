# G2D-0029 independent review evidence

Research only. Linux x86-64, 4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
Reviewed evidence tree bf8455f9 (94 of 94 hashes verified). Airfoil work uses a plain export of
tools/GHOST at main 9031e3af (hmatrix.py 33174230...). The row-rule grid uses that export plus the
two G2D-0023 overlays. `$S` in scripts is a private scratch root. Nothing here touches product code.

- `scripts/census.py` own driver: held-out validation, exact error of every row by list, one-list
  repair, extra draws, forced damage, tight ledger, optional dense-solution injection.
- `scripts/analyze.py` rows over the limit, rejection probability under the product's row selection.
- `scripts/dense.py` in-place dense LU of the exact HH matrix (22,794 unknowns) and comparisons.
- `scripts/aud6.py`, `one.sh`, `rowjobs.txt` all-row dense audit with the published row rule.
- `results/A.json` rejection draw with census and repair; `B.json` own control draw; `C.json` dense HH
  solutions injected; `N8.json` no repair (tiled fallback); `F6`, `F10`, `K8` other censuses;
  `D*.json` forced faults; `dense.json`, `census-summary.txt`, `row.jsonl`.

Matrices, solutions and per-row census arrays are not stored (size).
