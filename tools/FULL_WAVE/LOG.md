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
