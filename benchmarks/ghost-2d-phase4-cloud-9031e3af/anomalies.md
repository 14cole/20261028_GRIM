# Scope, exceptions and interpretation

## What changed in the experiments

The published Windows Phase 4 results covered 154 matched complete requests. Choosing the better of weighted and tight fitting separately for each request left 4,279 failed column checks across 18 requests, or 3,621 when considering just the two residual criteria. Seventeen requests involved the high-permittivity P3 coating. One involved coatLarge P3. The Windows table includes repeat thread budgets. It is not a list of unique geometries.

This Linux study used 9031e3af with the reviewed QR, correction and recovery patch in both arms. The Windows study used the original support QR patch. Comparisons here are within the Linux study only. The 13 meshes cover all 13 unique high-permittivity coating inputs implicated in those 17 Windows requests. All are refinements of the same shape. The snapshots are hashed after compact sorted JSON serialization. The 80-division snapshot was reconstructed by setting both segment division counts to 80 in the 88-division input and matching the exact published hash. Linux's 17,060-unknown scale test was the airfoil. The separate 17,496-unknown coatLarge P3 case requires its own dense audit.

## Measurement exceptions

The original two-thread exploration completed the standard, weighted and alternative airfoil solves. The combined dense audit stopped on the live RAM guard. It required 9.75 GiB when the safe limit was 8.61 GiB. No guard was bypassed. The a6-* arrays are retained as field-only observations. The subsequent four-thread study used two separate memory-admitted dense solves and exact RHS matching. The comparative residuals for W, X and P come from this split study. The proof-* case is its 0.5 GHz control.

The initial four-thread W solve overlapped the tail of the default unit suite for roughly 26 seconds. The first P run also overlapped other work. All first capture times are excluded from timing.csv. The untreated raw times include saving solution blocks or other instrumented work. Concurrent numerical studies include other CPU load. Only timing.csv is used for comparative time and process peak RSS. Its entries all have audit I/O disabled and ran one solve at a time. Two trials per method cannot resolve small speed differences reliably.

A preliminary rank logging run could not serialize an integer key. It was rerun with integer conversion before using any results. The original pilot experiment used a hook on the control tree for a6-P. Its fields matched those from the separately patched pilot-src in final6-P. The standalone alternative requires multiple successful direct SVD examples. It is included only for comparison.

## Limits

The main angular tests are monostatic, with fixed validation draws. The additional bistatic check uses a single cylinder and one incident direction. Most inputs are far from deep nulls. The full-row checks and analytic benchmarks cannot establish the proposed phase tolerance down to minus 80 dB for all inputs. The analytical references cover concentric cylinders only. The complex angular reference for the asymmetric cases is dense double-precision LU on identical meshes. A single machine, a modest number of distinct shapes, two timing repetitions, one fixed angular batch size and one dominant frequency limit generalization. No fresh Windows, macOS, GPU or out-of-memory experiment was conducted. The existing resource forecasts and validation cutoffs are unchanged.

The synthetic study counts a full refetch when the candidate's factors cost at least as much as the exact list, following the assembly code. It measures coefficient requests on manufactured arrays. It cannot be interpreted as wall time, as the frequency of such cases in real geometries, or as a worst-case bound.
