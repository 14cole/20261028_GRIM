# PR 31 independent cross-check

## Integration

The archived witness from Claude's commit `e4343b6` completed on main `5d39208`, failed on PR head `1f64447`, and completed on corrected head `25923c1`. A Compressed `numpy.linalg.LinAlgError` on the original PR aborted the quadratic mesh. On the corrected head, each of the quadratic and cubic meshes continued to the Dense backend already present in its admission record. The type is a subclass of `ValueError`. The change restores the more specific exception handler's priority. The regression also verifies the original failure reason survives and the new Dense resource planner is never called for that exception.

PR [#31](https://github.com/14cole/20261028_GRIM/pull/31) was merged at `0d0ffcb`. All 110 GHOST tests passed on Linux and Windows x64. The macOS native validation jobs on Intel and arm64 also passed. [Windows tests](https://github.com/14cole/20261028_GRIM/actions/runs/47443137703) · [macOS tests](https://github.com/14cole/20261028_GRIM/actions/runs/47443094959)

## Independent rescoring of the two archives

The 5.25 GiB tilted-strip result from Claude agrees with the funded Dense fields on the same mesh to 1.58e-16 TE and 9.65e-15 TM in maximum complex error normalized to each polarization's peak. Both use 4,852 cubic panels and 180 monostatic angles. The 382 GHz slice of the 382/383 GHz sweep is bit-identical to its funded reference. The 383 GHz slice contains 180 finite values per polarization and passed certification. It has no independent funded reference in the supplied archives. The comparison script selects frequency explicitly because Claude's single-frequency scorer skips arrays of different lengths.

Codex's original published archive contains the two disputed 4.00 and 5.25 GiB runs under `memory/release/release-4.00/` and `memory/release/release-5.25/`. Process-tree peaks recomputed from the RSS samples are 3.627 and 4.986 GiB. Claude measured 3.637 and 5.080 GiB on his host. The low-grant run refused and produced no field file. The published 5.25 GiB fields agree across the two hosts to 6.60e-16 TE and 1.81e-14 TM. The earlier funded pentagon and chevron controls were bit-identical and the dielectric control agreed to 1.06e-15 or better. See `handoff-audit/verified.json` and `handoff-audit/README.md` for a replay against pinned Git blobs and all 697 archived checksums.

The original disk-workspace refusal can be identified in two traced pentagon failures. The public diagnostics of those runs omitted it. The uninstrumented failure cannot be assigned the same cause from its saved record alone. These losses occurred on the pre-existing ordinary Dense fallback, which already had Dense in its admission record.

## Reproduce the exception regression

From a checkout containing the three commits, set REVIEW to this report's directory and run the following with GHOST's Python dependencies installed.

```sh
for sha in 5d39208 1f64447 25923c1; do
  mkdir -p "/tmp/ghost-pr31-$sha"
  git archive "$sha" tools/GHOST | tar -x -C "/tmp/ghost-pr31-$sha"
  python "$REVIEW/baseline/witness_linalg.py" "/tmp/ghost-pr31-$sha"
done
```

The files in `baseline/` include both controls, the corrected result and the Linux test log. The witness injects the exception at the controller boundary. The physical geometry experiments use the normal numerical implementation.

## A genuine multi-region recovery

An independently constructed 15 GHz case used a PEC pentagon beside a detached lossy magnetic dielectric. On product `1f64447` with 6 GiB, Compressed hit its condition-probe iteration cap at 9,832 quadratic unknowns and again at 14,748 cubic unknowns. The actual regional guard admitted each same-mesh Dense retry. Both polarizations completed in 754 s with 4.979 GiB peak process-tree RSS. The original 4,896-panel mesh passed certification and the numerical quality gate.

A separate Linux machine ran stock explicit Dense with 13 GiB. Its measured mesh coordinates, connectivity and primitive IDs matched those reconstructed for the recovery mesh. Scoring all 180 complex monostatic fields per polarization gave 2.50e-16 TE and 7.19e-16 TM relative to each reference peak. The comparison establishes algebraic agreement on the same discretization. The explicit Dense job used 10.543 GiB and a different host. Stock Automatic's eventual result on the mixed geometry at 6 GiB was not measured.

The raw fields, literal geometry, mesh fingerprints, event and RSS traces, and scoring scripts are at commit `d10924c` on `codex/ghost-multiregion-recovery-witness-2026-12-04` in `audits/codex-2026-12-04/multiregion-recovery/`.

## Ordinary rejection through the public runner

Separate PR #32, product head `56940a9`, also records *why* ordinary Dense was rejected when another backend ultimately publishes. An independent physical check used a 60 GHz pentagon, disk residual storage, 1.5 GiB grant and 180 angles. The clean process selected Dense on the 1,172- and 1,758-unknown meshes. A second process deliberately held about 1,451 MiB before entering the public solver. The real preallocation check refused each new Dense matrix. Compressed then certified the same 586 cubic panels. Its fields agreed with clean Dense to 1.01e-13 TE and 2.10e-13 TM. A second occupied run wrote a recovery folder. Reopening the folder restored both original exception records, and the Solve report included each reason exactly once.

The occupied process peaked at 1.66 GiB including the deliberately held allocation. The grant is a resource-admission input, not an operating-system cap on the entire interpreter. This experiment demonstrates the documentable decision on a real solver path; it does not measure typical RAM use. The scripts, raw fields and live and reopened diagnostics are under `rejection-job/`. A spawned-worker propagation check and a recovery/export check are under `allocation/`.
