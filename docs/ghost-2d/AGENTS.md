# Maintaining the GHOST 2D research notes

These conventions apply only to files under `docs/ghost-2d/`. Solver defaults, run instructions and numerical limits live in [the GHOST documentation](../../tools/GHOST/README.md) and source.

- State the code revision for each claim. Separate reviewed heads, merged heads, unpublished trials and proposals. Link the original PR, report or data when available. Preserve contrary results and unresolved cases.
- Use [the benchmark protocol](BENCHMARKS.md) for comparisons. Label extrapolations, fault injections and comparisons against another compressed run. Distinguish full-row algebraic checks from mesh convergence.
- Add new evidence to the relevant page and link it from the index if it changes a decision. Use stable repository paths or commit links. Keep raw field exports, local environment files and scratch data out of this guide.
- For documentation-only edits, check relative links, anchors, table structure, revision references and the changed paths. A new measurement belongs with its test conditions and limitations.

## Result template

Copy the relevant fields into a research note. Mark unavailable data explicitly.

```text
Question and decision
Baseline, candidate, merge status and evidence link
OS, CPU, RAM, Python, numerical libraries, native library hash, threads
Geometry path and hash, units, material values, frequencies, mesh and unknowns
Incidence grid, polarizations, batching, requested and actual backend, modes
Commands, seeds or recorded validation draws, repetitions and run order
Wall time by run and stage, peak memory and method, retained and scratch bytes
Reference, max physical and equilibrated backward errors, VV and HH differences
Fallbacks, failed attempts, warnings, exclusions and untested cases
Decision, reason to revisit and next discriminating test
```
