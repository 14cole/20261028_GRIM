# Regional coefficient assembly review

Product under test was 414bb11. The only edits evaluated here are in a disposable export produced by build_candidate.py. No changes to assembly, scheduling, storage formats, tolerances, mesh, or gates were submitted to the product.

## Independent fixture and metric

regional.geo is a closed lossy dielectric shell enclosing an offset, lossy magnetic core, plus a disconnected PEC triangle. The study used 6 GHz, fixed P1, explicit Compressed, both polarizations and all 180 monostatic angles, through run_fresh in a fresh process. The generated regional systems had 2,178 unknowns. airfoil.geo is the shipping geometry in inches. At 4 GHz the fixed P1 system has 11,392 unknowns. It exercises an exterior closed by several joined arcs. These cases test the same Compressed assembly code as the survey. They do not duplicate Claude's 15 GHz certified Automatic workload.

The candidate reuses the two query-local DOF maps in fused_outputs, obtains unique sorted IDs directly for singleton routes, and shares already-computed row/column IDs within a query. It still unions multiple routes that share a wavenumber and source. It adds no frequency-to-frequency or solver cache. Every timed run includes allocation, routing, taking the factor, and solving the fields. Wall time for the hosted comparisons is measured by the parent process from interpreter launch through writing and exit. No plotting or GUI is timed. In-job time excludes import, fixture parsing and writing. Whole-process high-water RSS is measured with getrusage. The uninstrumented sequence on each VM was stock/candidate/candidate/stock.

In separate observer runs perf_counter intervals count time inside PreparedOracle.get_with_error, including fused_outputs and _selected_route. In the paired mode, assembly of coefficients for gathered requests happens in assemble_groups after per-polarization route preparation. With multiple threads, the reported sums can overlap across calls. They cannot be added to produce total elapsed time. The controls compare complex fields directly with the first stock run. A separate check compares the byte-level contents of routing plans at the query boundary.

## Attribution of Claude's original profile

The 132, 176 and 102 second samples are entire certified runs. CPU seconds over elapsed time give reasonable job-level average core utilization. cert.py samples sys._current_frames every 100 ms, counting a Python thread if its leaf filename and function fail to match five known wait frames. A multi-threaded C or Fortran library can have active threads with no Python frames; other sleeping Python threads can still have unmatched frames. The profiler reports how often it saw a frame, not core occupancy or exclusive CPU time. A sample in native/far.py:run may represent a compiled integral evaluation. Similarly a sample in fused_outputs can include NumPy and sparse-array work. A fixed percentage of complete wall time recoverable by a Python rewrite cannot be inferred from these percentages.

The shipping H-matrix builder already parallelizes independent interaction lists, with a per-level pilot group before the remaining far lists, ordered collection of results, and a shared storage allowance. It divides the available threads among concurrent list queries and limits inner BLAS threads while multiple outer workers run. The number of simultaneous list tasks varies with the mesh/tree and phase. These code paths explain why a 4-CPU grant does not imply that four threads do useful work for the entire solve. The study does not isolate a GIL bottleneck.

## Routing equivalence

The local check prepares genuine TE and TM oracles at 414bb11. For each it checks five query shapes (contiguous, sparse reversed, random permuted, empty rows and empty columns) on the independent fixture, the shipping airfoil, and a same-wavenumber variant where all three media have distinct impedance but identical wavenumber. All 30 stock/candidate SHA-256 comparisons matched across jump entries, loss bounds, row/column IDs, routing maps, weights, source masks and observation coefficients. The compared query plans exclude evaluation of the Green kernels. The complete field comparisons exercise that next stage.

One local single-CPU trace, on a machine shared with another experiment, had 240 per-polarization queries, 2,400 route selections and 120 assemble_groups calls. Stock/candidate inclusive route time was 1.64/1.05 s, including 1.13/0.64 s in fused_outputs. The separately invoked assemble_groups took 8.59/9.63 s. Both 180-angle fields were bit-identical. Use the hosted data to evaluate wall time.

## Reproduction

With the product checked out under /tmp/product and the evidence under a separate checkout, from this report directory run

```sh
python sweep.py /tmp/product /tmp/results-regional --case regional --cores 4
python sweep.py /tmp/product /tmp/results-airfoil --case airfoil --cores 4
python scaling/measure.py /tmp/product /tmp/results-scaling
cp -a /tmp/product /tmp/candidate
python build_candidate.py /tmp/candidate
python checks/check_routes.py /tmp/product checks/equal_wavenumber.geo 6 /tmp/stock.json
python checks/check_routes.py /tmp/candidate checks/equal_wavenumber.geo 6 /tmp/candidate.json
cmp /tmp/stock.json /tmp/candidate.json
```

Hosted studies use Linux x86-64, Python 3.13, NumPy 2.4.6, SciPy 1.17.1 and the shipped Linux native libraries. The workflow pins GHOST to its full commit SHA. Windows was outside this assembly study.

## Results and decision

| Fixed mesh | Uninstrumented stock, fresh s | Prototype, fresh s | Change in median | Peak process RSS, stock / prototype MiB | Fields |
| --- | --- | --- | --- | --- | --- |
| Offset core/shell and PEC, 6 GHz | 7.63, 7.25 | 7.06, 7.11 | 4.8% faster | 341–345 / 340–341 | Bit-identical |
| airfoil.geo, 4 GHz | 51.17, 51.65 | 50.81, 50.84 | 1.1% faster | 1173 / 1157–1188 | Bit-identical |

These small improvements come from a balanced pair of observations per variant on each hosted Linux VM. The in-process wall time reductions were 3.2% and 1.1%. All twelve runs including four instrumented controls produced bit-identical fields compared with their same-mesh stock reference. The candidate avoids repeated within-query work. It can temporarily hold references to arrays of selected node IDs through fused_outputs. The whole-process figures include that cost and show no consistent RAM increase or reduction.

On the independent body, the separate traced pair measured 1.23 / 0.99 s cumulatively inside get_with_error across the worker calls, of which 0.68 / 0.51 s was in fused_outputs. On the airfoil, 1,890 regional queries performed 30,240 selections. The summed query time fell from 16.66 to 15.13 s, including 10.39 to 9.58 s in fused_outputs. Neither result represents an exclusive wall-time fraction. A further attribution caveat in Claude's sampler is that hmatrix.py defines six nested functions named visit (absolute products, position and range products, balanced scaling), which the sampling key combines.

A separate Linux VM exposed 2 physical AMD EPYC cores with 2 hardware threads each. Giving stock GHOST 1, 2, and 4 *logical* CPUs gave median complete-job times of 10.08, 7.22, and 7.22 s on regional.geo over forward/reverse runs. Simultaneous process CPU/wall during the solver was about 1.0, 1.5, and 1.5 CPU equivalents. Raw process CPU samples include native worker threads. GHOST resolves automatic assembly and BLAS against physical cores within the supplied grant, so on this host the 2 and 4 logical CPU grants normally resolve to the same 2 threads. This small-job plateau cannot predict behavior on four physical cores or a larger workstation. The shipping H-matrix does issue parallel work.

**Decision.** Keep these exact routing simplifications in research. The measurements locate real repeated work, with a smaller complete-job payoff than the profiler headline suggests. A substantial speed claim would need repeated complete certified jobs on representative large multi-region geometries, platform-specific inclusive/exclusive time or native-aware traces, policy gates enabled, and an explicit measurement of the memory of any proposed persistent routing template. Neither a change to the cluster scheduler nor a broad movement of routing into native code follows from this experiment.

The hosted study completed at GitHub Actions runs 47632355919 and 47632761359. GitHub artifact archive digests, verified after download:

```
7666430004352b379b028110edf5dbc6d4a4727be636602174e5d52a49bb46c6  regional.zip
7f7159a2a9f1c91b5d242101b95a7a4192c993d78455d1a19f5559d21d0d3d13  airfoil.zip
2085ddd6eca11687fa72d5b250f281972729a86581de23401e1389d9d3fa6a3b  scaling.zip
```

The extracted files included here retain all hosted angle fields and process timing records. Local files hold the routing-plan hashes and additional one-CPU fields. This is a same-mesh performance/regression comparison; it supplies no independent physical error estimate for either fixture. No Windows, macOS or 32 GB workstation timing was performed.
