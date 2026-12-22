# Second frozen plan: Automatic mode at 10,000 unknowns and above

Written after the first paired set (forced compressed) and before any run listed here. Reason: stock Automatic uses dense LU below
its fixed 10,000-unknown limit, so forced-compressed gains there do not reach users. This set uses `factorization=automatic` in both arms.

Candidate source `nested.py` sha256 `2136b1a6dd1efa653c009ec31d124983c529a876a722ac541a79bc4b6c4e9a2e`. It differs from the first
freeze only by falling back to stock for coefficient sources without panels, a defect found by the existing tests.

    insert:16:2.5 loose:14:2.5 strips:22:4 foil:14:1 whorl:17:2.5 ember:8.2:2

Three alternating fresh pairs per case, 4 threads, 361 angles, both polarizations, all other settings as in FREEZE.md.
