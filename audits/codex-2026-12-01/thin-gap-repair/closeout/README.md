# Independent check of Claude's PR 11 acceptance

**Recommend merging PR 11 at `31b5c37`.** Claude tested the production change on `80a4d9a` against main `394f782`. I rescored the underlying reference and result arrays, reran the eight repo tests on Linux, replayed the fresh native fixtures, checked the cutoff on both kernel paths, and ran Dense and Compressed on the held-out body. The release-candidate tree is unchanged by this review. [PR 11](https://github.com/14cole/20261028_GRIM/pull/11) · [Claude's report](https://github.com/14cole/20261028_GRIM/blob/80a4d9a/audits/claude-2026-12-01/pr11-review/REPORT.md)

## What the new geometry establishes

The test at 5 GHz uses a lossy coating around a conductor and a detached dielectric bar across a 0.10–0.22 mm gap. It solves both polarizations over 180 monostatic angles. On the finer P3 mesh at the original placement, archived stock refused in all three timing runs (median 206 s and 9,727 MiB). The candidate completed all three (median 43 s and 3,005 MiB). Automatic Standard used a different, 453-panel mesh and both versions produced identical fields at the two measured placements.

Fresh Linux solves on the coarser fixed P3 mesh used 1,509 panels and 7,167 unknowns. Dense at placement A, rotated 34 degrees and shifted by (41.3, -27.9) metres, reproduced Claude's archived complex fields bit-for-bit. The job completed in 42.45 s at 2,649 MiB. Compressed at placement B, rotated 214 degrees and shifted by (-3120, 4975) metres, agreed with Claude's Dense fields at the same placement to 6.96e-11 TE and 1.41e-10 TM, relative to the peak over angles. Both compressed factors used the hierarchical matrix operator. The job passed its solve quality gate, evaluated 32 thin-gap entries over 12 calls, and completed in 52.03 s at 955 MiB. These are single runs at different placements on a shared host.

I verified the fine mesh's agreement with the order-8, depth-10 Nyström calculation at the origin, 4.06e-8 TE and 5.26e-8 TM. The two Nyström levels differ by up to 4.20e-6. Report the smaller values as agreement between methods. For reproduction, Claude's `jobs_score.py` defaults to the missing `ref_gapped` output at this revision. The saved successful reference is `results/ref_gapped_8_10.npz`. The companion `score_fields.py` reads that file directly.

## Local quadrature, boundary and cost

The 760 new fixtures include 696 qualified returns and 64 over-limit refusals. Scoring each S and K block against its own reference norm and each significant moment against its own magnitude confirms the acceptance. The fresh 696 returns matched Claude’s archived native blocks bit-for-bit. All 15,120 significant moments in the new suite meet the 1e-8 tolerance, with a worst error of 1.07e-9. The cutoff script was rerun with all 120 inputs through each kernel path. All 240 decisions matched mesh qualification. The old suite retains nine convergence refusals on nearly coincident pairs. The explicit over-limit refusal includes some coarse inputs stock happened to calculate accurately on these fixtures.

On the five-strip timing case Claude measured 22.48 s on stock and 23.88 s on the candidate, a 6.3% median increase. Our original pinned series measured a 4.3% increase. A few percent of wall time on a geometry that repeatedly uses thin-gap integration is credible. Neither four-repeat series measures a general slowdown. The measured frame-construction cost of about 0.16 s on Claude's fixture explains only part of the 1.41 s median difference. Defer a native rewrite until a representative workload justifies it. Retain the held-out body as a release regression fixture. A physical 32 GB desktop remains untested. The previous Windows Server 2022 run covered this candidate's production tree. [Windows result](https://github.com/14cole/20261028_GRIM/actions/runs/46680770972)

## Reproduction

Set `CLAUDE` and `CANDIDATE` to absolute checkouts of `80a4d9a` and `31b5c37`. Run these commands from this directory on Linux.

```sh
export GRIM_ROOT="$CANDIDATE" OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2
r="$CLAUDE/audits/claude-2026-12-01/pr11-review"
mkdir -p results/dense
python "$r/tree.py" results/dense/fresh.tree.json python "$r/wj.py" fixed gapped A 5 8 "$PWD/results/dense/fresh"
python score_fields.py "$r/results" results/dense
python "$r/tree.py" results/compressed.tree.json python compressed_check.py "$CLAUDE" "$CANDIDATE" results/compressed
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python "$r/../guard-review/pairs.py" run "$r/results/fixtures2.npz" results/new_native.npz native single
python score_new_pairs.py "$r/results" results/new_native.npz
(cd "$r" && python cutoff.py)
```

The evidence ZIP contains the fresh fields, scores, process-tree measurements and fresh single-pair outputs. The dense and compressed comparisons use the archived fields at the matching placement. Physical desktop benchmarks and a fresh Windows run fell outside this review.

SHA-256 for `EVIDENCE.zip` is `90b071b2c571e0866471bfc25178bcc8b417d0586522a4828b3c64e722b74da9`.
