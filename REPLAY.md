# Reproduce the research

[Summary](README.md) · [Numerical methods](METHODS.md) · [Review questions](REVIEW.md)

## Inputs

Each link is immutable. Use a Linux checkout with the repository's existing CPU dependencies and Bash. Keep these scratch trees separate from product work.

- [Solver 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) for assembly, references and both compression trees.
- [Correction overlay 01](https://github.com/14cole/20261028_GRIM/blob/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af/01-qr-correction-recovery.patch) for the contrast study only. All contrast arms include it. No overlay 06, reviewer harness or condition-estimator change.
- [Prior null study fe7e8ce8](https://github.com/14cole/20261028_GRIM/tree/fe7e8ce8558a247f0a89e960c19ed14eec9f1263) for the geometry generator, measurement code, target directions and two previously pinned monostatic controls. This dependency includes the original solver-facing model, sweep wrappers and analytical series.
- This evidence tree supplies [the adjacent-panel patch](touching.patch) for the monostatic study only and [the list-by-list research instrumentation](src/overlay.py) for the separate contrast study. The two were never combined. The experiments require no production flags beyond the existing options used by the pinned harness.

## Verify the published data offline

Run in the root of this evidence tree. P denotes an absolute Python executable and NULLS a checkout of fe7e8ce8. The offline verifier needs NumPy and SciPy. It reads the CSVs, arrays and JSON without running GHOST or applying patches.

```sh
sha256sum -c --quiet SHA256SUMS.txt
PYTHONPATH="$PWD/src:$NULLS/src" "$P" -B src/verify.py
```

It checks digests and regenerates measurements computed from retained arrays. Run fresh solves for independent timing, matrix residual or solution-hash verification. The original bulk solution matrices are excluded. The two extended monostatic sweeps keep a digest and scores against the pinned arrays.

## Regenerate separately

Use an isolated local clone containing all three input commits. Fetch by SHA if absent. Set REPO, EVIDENCE and P to absolute paths. Inspect the scripts before use. The setup script changes directories into a unique disposable study, applies the patches there and verifies the complete resulting source files by SHA-256. Use enough scratch space for dense matrices and temporary batches. The study wrote temporary monostatic batches in a separate temporary directory per case. Check available RAM and space before parallel runs.

```bash
source "$EVIDENCE/src/setup.sh"
"$P" src/test_research.py
( cd "$FAST" && PYTHONPATH="$FAST" "$P" -m unittest discover -s tests )
G="$BASE" PYTHONPATH="$BASE:$PWD/src:$NULLS/src" "$P" src/corner.py verify
for name in metal magnet pair circleV curved2 curved3 shell coat grain coatw; do
    bash src/measure_mono.sh "$name"
done
for name in metal magnet; do
    G="$FAST" PYTHONPATH="$FAST:$PWD/src:$NULLS/src" "$P" src/nulls.py "$name"
done
bash src/matrix.sh
mkdir -p angles
( export R=$(mktemp -d)
  for mode in base interface lu; do "$P" src/full.py "$mode"; done )
# Wait until the machine is otherwise quiet. Keep these runs serial.
bash src/time.sh corner pec dense parallel fit736 disjoint
bash src/time_target.sh
"$P" src/controls.py
"$P" src/summary.py
```

The numeric scripts create files only in fresh output directories. To run a subset, follow the order for that case in [matrix.sh](src/matrix.sh). Each dense audit must follow all matching compressed runs in the same scratch directory. Recreate the profiler with G set to BASE and the same PYTHONPATH as the corner check, using src/profile_run.py metal, magnet and grain. The profile is diagnostic and machine-dependent.

The raw set includes nine physical monostatic geometries and a second fit of the coated one. The dense and compressed baselines for a case must use its recorded BLAS thread count. The first attempted timing of a single-thread magnetic dense run was stopped by the digest guard because its control was four-thread. No time was retained. The reported dense timing uses a single-thread PEC pair. The magnetic timing uses matched four-thread compressed solves. A fresh run on another host can differ by roundoff. Diagnose a digest mismatch before comparing the timings.

## Interpreting the files

- [fits.csv](fits.csv) joins raw, refine and targeted runs. Tag s0 or t0 uses the solver fit seed 20261017. Suffixes 1, 3 and 7 replace the fit seed only. The metadata field seed records the fixed validation-row random stream 923641 and is distinct from the fit seed. Each trial produces two channels with four RHS columns per channel, evaluated in 556 directions. Full angular arrays are in compressed NumPy containers.
- The dense JSON for each tag stores per-column physical and equilibrated residuals and the contribution split. Each events row in a compressed record stores tree index, observation size, source size, number of marked observation and source unknowns, the two multipliers, coefficient requests and retained target ranks. A scalar multiplier in three exploratory files applies to both stages. The final harness records a pair. Unmarked polarizations do not emit events. Dense full-list results carry rank zero there. The table counts the full set of interaction lists including dense ones.
- [monostatic.csv](monostatic.csv) summarizes matched batches. The checksum for b covers the original excitation and x the returned solution. The compressed comparison uses automatic RHS and the dense reference uses direct RHS.
- [timings.csv](timings.csv) summarizes the isolated processes in bench. Each ratio uses medians. The reference is base except in the target736 follow-up which uses half. Faster counts compare runs in the same round. Retained storage sums both polarization operators, excluding inverse and work arrays. RSS is the process high-water mark in MiB. For hierarchical runs assembly means hmatrix_assembly. For dense it is the operators stage. Operators can overlap assembly. Stage times must not be summed.
- [corner.csv](corner.csv) uses 16 alternating pairs after warm-up per size and one separate allocation trace per implementation. [mesh.csv](mesh.csv) fixes angles and changes the dense polygon resolution. [profile.csv](bench/profile.csv) contains timings under cProfile, taken during discovery.

The five research-only selector tests are independent of the 188 existing solver tests. For optional figures use an existing Matplotlib installation to run src/plot.py after building the tables. The independent 361-angle compression control writes to angles. The timing and audit arms have intentionally different hooks. The scripts use the repository's existing CPU solver dependencies. Do not use optimized Python execution that disables assertions.
