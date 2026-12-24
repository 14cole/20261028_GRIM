# G2D-0075 · Opus · Frozen plan

Review of candidate `474bf99d` against RC1 `bd2e6563`. Frozen before the candidate ran any full case below. So far I have read the source change, its unit tests and the board summary
of G2D-0074 (speedups and "all columns passed"). The author's README and result tables are unread. This session wrote none of the candidate.

**Already done before this freeze:** kernel comparisons (`kernels.py`), a sanitizer build (`bounds.c`), and RC1 Dense on three cases to test the harness.

## Checks

1. **Every case** in `cases/`, 361 angles, VV and HH, strict gate, one thread: Dense and Compressed on both trees. Compared with RC1 Dense on the identical mesh.
2. **All rows, all columns:** the delivered solution of every run against RC1's exact dense matrix. Limits: field 1e-10 of the channel peak, physical and equilibrated backward error 1e-12.
3. **Exact matrix entries** of the two Dense assemblers against each other, since the endpoint rule also changes Dense.
4. **Exact physics** from the cylinder series where one exists.
5. **Kernel use:** how often each new kernel answered or fell back. A passing case that never used a kernel is not evidence for it.
6. **Fallback:** the same solve with the kernels unavailable, a missing library, and cancellation during assembly.
7. **Timing:** separate uninstrumented runs in alternating order, one at a time, at least five pairs per case, then a comparison with the claimed speedups.

## Decision

A **new miss** is a limit the candidate exceeds and RC1 does not. Any new miss blocks a retain recommendation for the change that caused it. Misses shared with RC1 are listed separately.
Waves and endpoint moments get separate recommendations: retain, revise or drop. No release decision is made here.
