# Polynomial spool accounting: plan, written before opening Codex's results or patch

Read so far: the request, and production code on main 5d39208 (`compressed/runtime.py _projected_regional`,
`compressed/retained_storage.py`, `compressed/polarization_cache.py`, `compressed/operator.py`, `execution/memory_budget.py`,
`twod/assembly/polynomial_pair.py`). Not opened: anything under `audits/codex-2026-12-03/paired-spool-reload/poly/`,
including `README.md` and `resident-accounting.patch`. I will apply the patch to a scratch copy before reading it, run my
checks, and read it afterwards.

Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows.

## What I expect from the code

In `_projected_regional` the fine TM operator is a `SpooledOperator`. It is loaded (`fine_tm.load()`, `loaded = True`), projected,
then handed to `RetainedOperatorSpool`, which writes its tiles to disk, clears them and sets `spooled_payload_bytes`.
`StreamedOperator.resident_bytes` subtracts `spooled_payload_bytes`, but `SpooledOperator.resident_bytes` overrides it and
returns `self.bytes` whenever `loaded` is true. So the ledger (`payload_bytes`) should keep charging the whole TM payload while
it is on disk. The fine TE operator is a plain `StreamedOperator` and should already be right.

## Controlled fixture and expected bytes

A `SpooledOperator` and a `StreamedOperator` built with GHOST's own classes from hand-made dense tiles: 4,096 unknowns on a line,
tile 128, 32 groups, 1,024 tiles of 128 x 128 complex = 262,144 bytes each, payload P = 268,435,456 bytes (256 MiB).
M = the operator's metadata bytes (`bytes` before any tile; measured, the same on both trees).
L = bytes of tile arrays actually held in `operator.tiles` at that moment (measured directly).

| Stage | L | Charged on main (expected) | Charged with a correct fix |
|---|---|---|---|
| A. SpooledOperator after `load()`, before the second save | P | M + P | M + P |
| B. After `RetainedOperatorSpool`: tiles on disk | 0 | **M + P (wrong)** | M |
| C. During `restore()`, after k = 256, 512, 768 tiles | k x 262,144 | **M + P** | M + k x 262,144 |
| D. After `restore()` | P | M + P | M + P |
| Same four stages for a plain StreamedOperator | as above | already M, M + k x 262,144, M + P | unchanged |

Pass for the patch: every reading equals M + L exactly at all stages for both classes; never below M + L (live arrays always
charged); readings for the plain StreamedOperator and for a SpooledOperator that was never re-saved (before load: M; partly
loaded: M + loaded; loaded: M + P) identical to main.

Refusal behaviour, same operator, inside a memory-ledger scope with an explicit grant:
- Grant 400 MiB: reload needs P + 16 MiB of new memory. With the phantom charge main should refuse (M + P already "owned");
  the patch should load and verify all tiles.
- Grant 200 MiB (less than P + 16 MiB): both must refuse. This is the truly underfunded case.
- Grant 1 GiB: both load.
I will record RSS at each gate so an RSS-driven refusal is not mistaken for the ledger charge.

## Material run through the opt-in path

Fixture (mine): two-region body, an outer lossy dielectric pentagon in air with a nested, scaled inner pentagon of a second
lossy magneto-dielectric (no shared junctions), fixed panel counts totalling about 300 so the cubic system stays under the
1,024-node hierarchical threshold that the projection path requires. Explicit Compressed, quadratic basis, certified
monostatic entry point (quadratic and cubic solves), 3 GHz, 180 angles, both polarizations.

Runs: main and patch with `GHOST_POLYNOMIAL_PAIR=auto` at a funded budget (9 GiB) and at the smallest budget I can find at
which main still completes the paired path (halving from 9 GiB, at most 6 steps); main and patch with the variable unset
(default independent assembly); Dense certified as the funded reference.

Recorded: the pair evidence (`project_quadratic`, `reuse_cubic_operator`, or `independent_assembly` with its reason), ledger
charge at the cubic TM restore, any refusal, wall time, certification, and max over angles |F - F_ref| / max|F_ref| per
polarization.

Pass: with the variable unset, main and patch give bit-identical fields and identical evidence; with `auto`, fields within
1e-9 of Dense and 1e-12 of main where both complete; certification unchanged.
"Changes the admission decision" means a budget where main falls back or refuses and the patch does not (or the reverse).
"Demonstrated loss of a complete solve" means main raises or fails to publish where the patch publishes. A falling back to
independent assembly that still publishes is a cost, not a loss; I will report it as such with wall times.

Verdict rule: merge if the controlled table passes exactly, refusals behave as above, the default path is unchanged and nothing
regresses in the non-GUI tests; revise if a live array can go uncharged or an unrelated class changes; drop if main already
reads M + L.
