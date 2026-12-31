# Full wave work log

Read this first on resuming. Repository 14cole/20261028_GRIM, branch
codex/full-wave-solver only. Start 6312c43428a4ee664236a4b226a226a34e881754.
Keep all work here except the Windows workflow. Commit and push each step.
No PR. Use generic commit identity. Scratch outputs stay in ignored scratch/.

## References

Preserved the four requested Python files under their original relative
paths here, verbatim from 8ec6105e5396e4ed876f6f1ea22594f58182d51f. Run
`python orchestration/reviews/UPD-264/exact.py` and
`python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd`
from this directory. The series self-check passed. Compare the separate
dense solver at 9f3ea0a0147df0587cea2e44eb8eae80a0510d09 as a black box.
Its outputs and binaries must stay out of the implementation.
Next build a slow independent surface-current solver, measure alternatives,
then implement the chosen fast method, materials, optimizations, challenge
cases and handoff. Record unsuccessful tests and outliers too.

## Slow reference

All supplied fixtures generated on Linux. Independent flux-normalized
RWG electric equation in checks/reference.py. It uses a distance-power
recurrence for near integrals and edge grading for test integration. Verified
the scalar and first moments against direct quadrature away from the plane.
Reproduce results/reference.jsonl with OPENBLAS_NUM_THREADS=4 and
`python -m checks.reference_run LEVEL ORDER` for the pairs in that file.
At 0.5 GHz the sphere worst errors fell from 1.974 to 0.394 to 0.0905 dB
under subdivision. This is a discretization comparator, vulnerable at
interior resonances. Next compare candidate formulations and costs before
starting production. The repository rocket spans 60 units, use a documented
uniform scale to 100 inches. Scratch holds the generated references.

## Reference exchange

Built the standalone surface readers and field archive writer to support the
comparison harness. Exodus is the repository's own reader from the pinned
main revision with a provenance line, retained to match solid side tables.
No external source license was assumed. See `python -m unittest checks.test_files`
for exact GRIM comparisons, including raw complex and linear power, and the
cancellation test for same-directory replacement. The baseline sweep is
running with the external code in scratch only. Method experiments follow.

## Material table input

`python -m unittest checks.test_materials` exercises GHOST CSV aliases,
frequency conversion, complex interpolation and refusal of extrapolation,
active loss, duplicate frequencies, bad quantities, headers and widths.
An initial test compared interpolated floats bitwise. Changed the assertion
to allow rounding in NumPy's complex interpolation.

## Geometry checks for reference and candidate meshes

`python -m unittest checks.test_topology` verifies plane-cut union of the
crossing and stacked boxes by exact volume, rechecks manifold closure and
geometric intersections on both fin fixtures, keeps gaps open, removes a
buried PEC sphere and refuses point or edge-only solid contacts. This
operation is for closed PEC parts. Arbitrary junctions need field-aware
connectivity. Generalized CAD remeshing and equation selection remain.
