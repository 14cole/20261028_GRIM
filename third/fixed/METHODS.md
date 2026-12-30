# Scope and controls

This is the **filled seam minus intact metal** field. A fill-versus-air change in an existing trench is a different, usually weaker signal. The [six drawings and frequency list](../../paired/README.md#what-was-sampled) include a 0.1 mm opening, a shallow slot on a 1,115 mm panel, a resonant deep slot, a near-edge slot and the former 512-panel transition. Each frequency uses independent full-body monostatic runs at 0–180° in 5° steps. HH is axial electric, VV axial magnetic. Complex amplitudes are subtracted before taking magnitudes. We report 20 log10 of the magnitude ratio, plus magnitude discrepancy as a percent of the reference difference peak for that frequency and channel. The CSV also gives the complex discrepancy against the same peak.

The [plan](PLAN.md) predates these GHOST runs. No threshold changed. Every measured failure requires an absolute error over 3 dB. The [primary tensor spectral-element calculation](../../paired/fem/README.md) and [exterior boundary integral plus aperture mode calculation](../../paired/boundary/README.md) both solve for the change through the opening directly. They share physics and reciprocity, with separate meshes, operators and implementations. Neither invokes GHOST. [Convergence data](references.csv) show maximum local level changes of 0.01223 dB between orders 5 and 6, and 0.00111 dB from 160 to 320 modes. Final levels agree within 0.02042 dB. Use the order-6 element level for error reporting and 320 aperture modes as the cross-check. All 2,516 samples meet the reference gates. Earlier known controls include waveguide admittance within 0.00056% and the shallow-recess limit within 0.132%. At this precision a small discrepancy from one reference can lie within their disagreement. HH reaches 49.38 dB below peak and VV reaches only 16.31 dB below peak.

## What was run

* `fixed` uses the 2-D monostatic **Fixed, not checked** selection with both vertices retained on the intact top edge, N = 0, local material sizing, ordinary grading, P3 and automatic factorization. The [GUI defaults](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/ui/twod_options.py#L30-L48) apply to this workflow only. Both channels must pass the backend quality gate. No condition estimate or mesh convergence certificate is requested.
* `one` removes both extra vertices on the intact top edge. The shape is unchanged.
* `lip32` uses both vertices and [additional local subdivisions](../../paired/lips.py) on the filled and intact drawings independently. Split the mouth first if it has a single panel. Split terminal panels by thirds to a first length at most max(width/32, 1 micrometer).
* `shared` uses the same filled solve as lip32. It copies the actual graded exterior vertices onto intact metal when needed and requires exact equality of the sorted directed edges. All physical operators are rebuilt. The process-local hooks in [run.py](run.py) are for experiments in a single thread.

Current [local sizing](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/twod/meshing.py#L12-L25) has no coarsening switch on this Fixed path. [End grading](https://github.com/14cole/20261028_GRIM/blob/0d8c82042370d2dd04815b8040811fb09d57171b/tools/GHOST/ghost_backend/twod/geometry.py#L1282-L1330) is still applied according to the local junction, at lines 2631–2635 in that file. Drawing the same two lip vertices does not guarantee matching exterior panels.

## Reproduce

Use GRIM at 0d8c82042370d2dd04815b8040811fb09d57171b and the [pinned benchmark environment](../README.md#reproduce). From this folder, with GRIM and its tools/GHOST directory on PYTHONPATH and one BLAS thread, run the following commands.

```sh
python quick.py       # Recompute errors and trigger two known faults
python edge.py        # E 2.95 GHz single-edge misses, no GHOST import
python followup.py    # Add --redo for fresh uninstrumented solves
python bare.py        # Add --redo for the clean PEC controls
python audit.py --all # Check coverage, repeats and variant deltas
python context.py     # Re-evaluate both references and the older comparison
python analyze.py     # Per-angle, frequency, depth and control tables
python mesh.py        # Compare directed exterior segments
python compare.py     # Repeatability, units and refinement
python run.py E 3     # New full run of all four variants in trial/
```

A fresh full sweep uses `python run.py` with an empty data directory. `python extras.py controls` repeats baseline A, E and D in inches and at 1.5 times panel density. For staged screening, `python dispatch.py middle` and `python dispatch.py end` fill baseline pairs beyond the first three, and `python extras.py` adds the remaining variants. The same fixed fields may be reused across comparisons. For separate quiet timings use `taskset -c 4 python timing.py E A D` with an available logical CPU. Each run writes arrays, including both complex fields, and JSON metadata inside this folder.
