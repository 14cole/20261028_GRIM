# P1 adaptive quadrature on straight panels

**Decision. Fix the P1 integration defect independently of any grading policy.** `candidate.patch` is a one-file proposal against `0ebf027`. It applies cleanly and reproduces the tested source byte for byte. This research directory contains no edits to the shipping tree.

A user can trigger the problem with an ordinary closed PEC polygon. Our eight original edges describe a rotated notch with a mouth approximately 0.36 mm wide. All eight vertices turn, the file requests automatic material-wavelength panel counts (`N=0`), and the user supplies no artificial collinear subdivisions. Standard Automatic mesh certification, fixed-mesh Dense and fixed-mesh Compressed each exceeded our 16-second process limit. With the proposal they finished in 3.92, 3.01 and 2.88 seconds respectively, including startup, on one pinned logical CPU. The returned solver exports confirm Automatic selected Dense, explicit Compressed executed `compressed_cpu` and explicit Dense executed `dense_lu` for both polarizations. Both stock mesh-convergence gates passed. These are individual trials on a shared Linux host. A cutoff measures an elapsed lower bound.

## Cause

The parser returns in milliseconds. Batch diagnostics, stacks from fresh solve processes, and isolated integration of the exact same physical pair put the repeated work in the P1 near-panel double-layer integral. This occurs during assembly, before factorization. The panel-normal derivative includes the signed perpendicular projection of the difference between two integration points. Subtracting their world-space coordinates, then projecting a nearly tangential difference, injects varying roundoff noise into an integral that can be nearly zero. Parent/children differ by more than the local stopping criterion even when the physical kernel is already resolved.

In the independently constructed coated quadrilateral, the first 172-pair batch flagged 70 for refinement. The successive levels flagged 280 of 280, 1,120 of 1,120, 4,480 of 4,480, and 17,588 of 17,920. For one physical pair, the first single-layer relative change was `6.20e-12`, below the `1e-9` tolerance. The corresponding derivative change was `4.01e-4`, with a derivative block norm of only `2.71e-19`. The comparison denominator floors at `eps * max(1, L_obs*L_src)` and the code subdivides both parameters on each failure. At these sizes this can demand an absolute parent/child difference near `2.22e-25`. There is a maximum depth of 12. The observed mechanism is rapidly increasing bounded work. The natural notch also had 512 of 512 boxes still refining by level four. Inspect `results/own-witness.levels.jsonl`, `results/notch-primitive-n0-diagnostic.levels.jsonl`, `pair-fixture.json` and the `.stack` records.

## Smallest tested correction

For adaptive P1 near-pair integrals that need a derivative, express the two straight panels once in the differentiated panel's orthonormal tangent/normal coordinates. The differentiated segment has exact local normal coordinate zero. Keep the other segment's signed offset and slope. The usual translated Gauss-point difference now has a stable normal component. The proposal changes the geometry passed to the existing scalar and batched Gauss rules. It uses the shipped native binary when selected and the existing NumPy fallback. Quadrature order, tolerance, depth, panel classification, factorization and the S-only path retain their settings. It neither tests for a specific ratio nor introduces a geometric threshold that could zero a real gap. Windows remains untested.

`regression.py` is a proposed deterministic regression test. It directly integrates the captured pair, then shifts the second panel by `2e-10` and `1.8e-4` metres, tests observation/source normal derivatives, and exercises compiled batched, fallback batched and unequal-order scalar routes. A 325-box bound catches runaway work without a wall-clock assumption. A 64×64 Gauss reference obtains normal projections from the input double endpoints in extended precision. The regression verifies that the distributed `libghost_near.so` actually executed in native cases. Main passed 6/18 cases, all at the largest offset. The corrected code passed 18/18, using 5 or 21 boxes per case. Across both single- and double-layer matrices, the largest absolute entry error in the corrected results was `4.24e-20`. A near-zero derivative block does not support a useful percent-relative precision claim.

## End-to-end verification

Two independent checks distinguish the integration error from discretization error. First, on the **identical P1 mesh and basis**, `same_mesh_oracle.py` replaces only the failing near-pair batched integrator with the production general-polynomial 20/36-point Gauss implementation, whose adaptive controller bisects the longest physical side and has a separate error scale. All other equations and algorithms remain shared. Second, higher polynomial orders on the same geometry quantify the separate error of using P1. All field comparisons use `max(|F-Fref|)/max(|Fref|)` separately for the 180 complex TE and TM amplitudes at azimuths 0, 2, …, 358 degrees.

| Geometry | Panels / largest P1 system | Stock P1, parent wall | Corrected P1, parent wall / sampled peak MiB | Same-P1 independent integration, TE / TM | Corrected P1 versus stock P3, TE / TM |
|---|---:|---:|---:|---:|---:|
| Offset coated quadrilateral, 2.5 GHz, `.17` | 123 / 177 | >8 s | 2.16 s / 90 | 2.01e-14 / 2.02e-14 | 0.233% / 0.316% |
| Claude's wedge, 2.5 GHz, `.17`, two layers | 160 / 238 | >8 s | 2.74 s / 94 | 2.03e-14 / 1.65e-14 | 0.183% / 0.119% |
| Claude's wedge, 15 GHz, `.17`, two layers | 504 / 767 | >8 s | 4.63 s / 117 | 7.69e-13 / 4.38e-13 | 0.238% / 0.109% |
| Natural PEC notch, 2.5 GHz, `N=0`, fixed mesh | 43 / 43 | >8 s | 2.34 s / 86 | 1.00e-15 / 1.58e-15 | separate fine reference below |

P2 and P3 finished on both exact wedge meshes and the independent coated quadrilateral in baseline processes. P2 differed from P3 by at most 0.0118% over all three fixtures and both channels. Returning the P1 result promptly does not make P1 a high-accuracy discretization of these geometries. The Standard-certified natural notch differed by 0.118% TE / 0.0333% TM from a separate uniform P3 mesh with `N=22` per primitive. The fixed-mesh Dense and Compressed notch fields agreed to `2.13e-15` peak-normalized. Neither gated success nor the same-P1 oracle constitutes an independent physical continuum solution.

Successful baseline controls include a uniform coated quadrilateral (corrected fields bit-identical), Claude's `.5` wedge (max change `2.00e-14`) and an `N=10` grid on the natural notch (`2.26e-15`). Conversely, `.16` and `.18` also exceeded eight seconds on our quadrilateral, as did a translated copy of the natural notch. All returned with the correction. The proposed rule is geometric in origin. A ratio blacklist or a change to the mesh planner would miss ordinary CAD inputs. Two isolated open PEC strips were also tried. They correctly failed GHOST's closed-boundary TE prerequisite and are excluded from this evidence.

## Reproduction

Start with two isolated `0ebf027` checkouts, `MAIN` and `FIXED`, and a copy of this directory, `AUDIT`. Use the declared project dependencies. These scripts use Linux `/proc`, GNU `taskset` and CPU 0. Select an allowed logical CPU if reproducing in another cpuset. Place the copied `results/` in an archive directory before a fresh rerun, then create an empty `results/`. `trials.py` skips a trial if a same-name `.host.json` already exists.

```bash
cd "$FIXED"
git apply --check "$AUDIT/candidate.patch"
git apply --whitespace=nowarn "$AUDIT/candidate.patch"
cd "$AUDIT"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p results
python trials.py "$MAIN" "$FIXED" full
python trials.py "$MAIN" "$FIXED" controls
python run_regular.py "$MAIN" "$FIXED"
# Exits 1 on main as expected, with six passed and twelve bounded-work failures.
taskset -c 0 python regression.py "$MAIN" results/reg-main.json
taskset -c 0 python regression.py "$FIXED" results/reg-fixed.json
while read -r geo frequency label; do
  taskset -c 0 python same_mesh_oracle.py "$MAIN" "fixtures/$geo.geo" "$frequency" 1 "results/$label-oracle" --limit 100
done <<'CASES'
own.17 2.5 own
wedge-2.5-0.17 2.5 wedge25
wedge-15-0.17 15 wedge15
notch-primitive-n0 2.5 notch
CASES
python summarize.py
# Optional bounded diagnostics. The recorded RuntimeError is the diagnostic work limit.
taskset -c 0 python inspect_boxes.py "$MAIN" fixtures/own.17.geo 2.5 1 results/repeated-witness --limit 60
```

The exact `.geo` files are in `fixtures/`. `make_fixture.py` and `normal_inputs.py` generate independent geometry families. `results/*.host.json` record full-process wall time, sampled RSS and timeouts, while completed `.json` files include solver wall time and OS high-water RSS. These memory measurements use different mechanisms and intervals. Completed comparisons retain all complex fields in `.npz`. Public routes also retain the `.grim` export, including actual backend selections and mesh certification. `results/summary.json` can be rebuilt from the raw fields with `summarize.py`. The individual controls do not establish speedups or memory costs on well-behaved workloads. One Linux host tested. No Windows or 32 GiB desktop run.
