# Third frozen plan: final candidate

Reason, found after the second set: on `insert` at 12,654 unknowns (condition 4.1e5) stock misses the 1e-10 field target (1.6e-10)
and the second candidate misses it by more (3.4e-10). A 100 times tighter skeleton changes nothing; the shared list truncation tolerance
is the cause. The final candidate truncates its finished lists 10 times below stock's list tolerance (`TRUNC = 0.1`). That is the only change.

`nested.py` sha256 `e02d7bfdb6726e59bb2b0b4b2249d2aa78f6d96ff11347d0f9525e53fa27f331`; `hmatrix.patch` unchanged.

Automatic mode in both arms, three alternating fresh pairs each, 4 threads, 361 angles, both polarizations:

    insert:16:2.5 loose:14:2.5 strips:22:4 foil:14:1 whorl:17:2.5 ember:8.2:2 nestle:11:2.5

Also repeated on this source: 21-shape panel against dense references, and the existing 2D test modules.
Results of the earlier two candidates are kept and reported separately.
