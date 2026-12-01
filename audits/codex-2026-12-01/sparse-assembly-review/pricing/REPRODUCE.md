# Reproduce the timing comparison

Use Linux with the release Python environment and the original dependencies in Claude’s dated audit layout. Set GRIM_ROOT to a clean export of main at 394f782. Set CLAUDE_SPARSE to the sparse-assembly study directory at d633b9e, preserving the November 30 sibling survey and precision studies its job.py imports. Select one available CPU. Run from this directory with a new output directory to regenerate the comparison.

```sh
python run.py --cpu 1 --output /tmp/ghost-sparse-pairing
python score.py --results /tmp/ghost-sparse-pairing --claude "$CLAUDE_SPARSE" --output /tmp/ghost-sparse-pairing/summary.json
```

The wrapper uses Claude's own mixed shape, unmodified public fixed-mesh solve, code that exports the fields and all native acceptance gates. It passes 12 GHz, 40 PPW, fixed P1, one assembly and BLAS thread, 180 monostatic angles (0 through 358°) and two polarizations. The research counters are a factor with two settings:

- With counters on, Claude wraps every coefficient fetch with geometry incidence counting, tags each phase, and collects sums for coefficients and panel pairs. The study adds thread-CPU timing around the incidence precompute and individual panel set counts. These exclusive helper times omit phase timing and the counter lock/updates. The added clock instrumentation is charged to the counted setting.
- With counters off, shipping calls its original assembly directly. Nested executes the same skeleton, coupling, verification, fallback and publication code with its _begin/_end phase diagnostics disabled and no replacement of _Fetcher.__call__. Its own mandatory data structures and native fetch counters remain enabled. Each worker is a new interpreter, so installation from a previous worker cannot leak into the next run. Both variants load the same research modules and numerical dependencies. Fresh-process wall and process CPU time include imports, all requested fields and writing the output.
- The launcher uses a single permitted CPU and records the worker's CPU and wall plus Linux per-process high-water RSS using wait4. These records price a single process with native threads. Claude's original measurements used four threads and sampled RSS of a process tree every 20 ms. Cross-host and cross-thread timing ratios are inappropriate.

The two clean repetitions per method form A–B–B–A with a counted A–B in the middle. A single counted observation for each builder and a shared CPU quota make small timing differences unresolved. Prefer the direct helper cost and field comparisons for attribution. An observed time difference includes all remaining host and allocator variation. The work counters in the receipts are native logical fetch counts. See the independent native-count study for physical panel kernels and material-wavenumber multiplicity. This study does not exhaustively recalculate the operator.
