# Frozen benchmark plan (written before paired timing)

Stock: `9031e3af` (tree of tools/GHOST `dd7d372d3ad4619c20c3316508ff661fc354b56c`). Candidate: the same tree plus `prototype/`:

```
b97441301ff07b55f472662b0e9f895cf09c3ca5e4eec4d59b2620d570838ad1  nested.py
51c202297da9ee657824c6cbeb15e7000f71732a3da87aa599d3f13c59b84833  hmatrix.patch
```

Constants: separation 1.6, relative pivot floor 1e-14, skeleton margin 0.03, stock leaf 128. The margin was tightened from 0.1
after the `bridge` audit showed 8.2e-11 field error; all other shapes were first run at 0.1.

Paired timing: 361 angles (0 to 360 inclusive), VV and HH, P1, global mesh, forced compressed path in both arms, strict quality gate,
batch 256, budget 12 GiB, 4 threads on a 4-core Linux host, one process at a time, order alternating by repeat, 3 repeats.
Cases as name:panel scale:frequency scale. Shapes in `scripts/unseen.py` were not used to tune anything.

    notch:13.5:3 magnet:13:3 insert:12:2 loose:10:2 strips:16:3 foil:9.6:1 whorl:12:2 ember:6:1.5 nestle:5.5:1.5

Metrics: wall, sampled peak RSS, assembly, factorization, condition and solve stages, retained operator storage, coefficients.
Every loss and failure is reported. Decision rule: the one in DECISION.md (far construction at most 40 percent of stock,
unchanged gates pass, median whole-solver gain at least 15 percent).
