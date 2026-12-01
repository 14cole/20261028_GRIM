# PR 11 review plan (written before opening Codex's result tables)

Candidate `31b5c37` (branch `codex/ghost-thin-gap-calibrated-frame-2026-12-01`) against main `394f782`.
I have read the production diff and the handoff text only. Trees: `main` (394f782 export), `pr11` (31b5c37 export).

## 1. Pairs sent directly to `thin_gap_moments`

Reference: `../guard-review/pairs.py reference` (60-digit local frame from the stored doubles, graded Gauss; never imports GHOST).
A block is correct if S and K are each within 1e-8 of the reference in the Frobenius norm; K is also accepted when its error is
below 1e-8 on the S scale (`|dK| L / |S|`). Every call is isolated with a 45 s / 3 GB cap.

- **Old set**: the 995 pairs of `../guard-review/results/fixtures.npz`, unchanged.
- **New set** (`pairs2.py`, seed 20261202, 640 pairs), aimed at what the diff touches:
  - orientation: which panel is longer (ratio 0.2, 0.5, 0.9, 1.0 and exactly equal lengths), which is the observer, each panel
    reversed independently, both derivative conventions, rotations over the full circle (not only the first quadrant);
  - translation 0, 1e3, 1e6 panel lengths in a random direction;
  - lossy media: k = (kL/L) u with u = 1, (1-0.1j)/|.|, (1-0.5j)/|.|, (1-1j)/|.| so that |k|L is the stated value;
  - electrical length |k|L in {0.5, 2, 2.9, 3 (1 - 1e-12)} (inside), heights 1e-7 .. 0.03, both shapes, degree 1 and 3.
- **Cutoff set** (120 pairs): random lengths and orientations with |k|L = 3 (1 + d), d in {-1e-3, -1e-12, -2 eps, 0 as nearly as
  doubles allow, +2 eps, +1e-12, +1e-3, 10 (kL 30)}, real and lossy.

Rules:
- P1. No in-range pair (|k|L <= 3) returns a wrong block. One is enough for **revise**.
- P2. Every in-range pair with a converged reference returns, except near-contact pairs (overlapping faces spaced <= 1e-9 L, or
  touching ends) which may refuse. Any other refusal, time-out or memory failure in range: **revise**.
- P3. Every pair with `float(L) * |k| > 3` (the mesh qualifier's own arithmetic, L the longer panel by `numpy.linalg.norm`)
  refuses promptly (< 1 s) with the electrical-length message; none with `<= 3` gets that message. Same decision for real and
  lossy k. A pair on the wrong side: **revise**.
- P4. Batch = single to 1e-13 (S scale); native = NumPy kernels bit for bit.
- P5. On pairs main returns correctly, the candidate must also be correct (no regression).

## 2. Whole job on a narrow-gap body of my own (`body.py`, `wj.py`)

Body `gapped` (metres): a conductor quadrilateral inside a closed lossy coating (medium 1, eps 3.2-0.25j, mu 1.2-0.1j) whose
thickness varies from 0.15 to 0.30 mm around the contour, and a detached lossy bar (medium 2, eps 5.5-0.6j) under the lower
face, 22 mm long against a 50 mm face, across an air gap that opens from 0.10 to 0.22 mm. 5 GHz, TE and TM, 180 monostatic
angles (2 degree step). Thin-gap traffic therefore occurs in air and in a lossy medium, between unequal panels.

Runs, through the normal solver entry (`solve_monostatic_rcs_2d`, fixed cubic panels, Dense), each in a fresh process:
- placements: O (as defined), A (rotated 34 degrees, translated (41.3, -27.9) m), B (rotated 214 degrees, translated
  (-3120, 4975) m);
- meshes: 5 PPW / 8 layers and 8 PPW / 12 layers; plus Automatic standard at O and A;
- trees: main and pr11; thin-gap calls and pairs counted with `../guard-review/count.py`.
- Independent field: my Nystrom solver (`multi.run`, order 10, depth 14) at placement O.

The mapping between placements (angle shift and translation phase) is fixed on a plain conductor control with no thin gaps
(`plain`), run on main at O, A and B. The control's residual mismatch is the noise floor N_A, N_B.

Rules (error = max over angles of |F - F_ref| / max |F_ref|, complex fields):
- W1. pr11 at O against my Nystrom field: <= 1e-5 at 8 PPW / 12 layers, both polarisations, and no worse than twice main's
  figure where main runs.
- W2. pr11 at A and B, mapped back, against pr11 at O: <= max(10 N, 1e-8). A larger change means the frame is not placement
  independent: **revise**.
- W3. Where main publishes, pr11 against main at the same placement: <= 1e-9. A larger change is a field change caused by the
  frame and must be explained by main being the less accurate of the two against the Nystrom field, else **revise**.
- W4. Any pr11 refusal on these meshes is traced: an electrical-length refusal on a mesh the solver itself qualified
  (certification or the 4 PPW floor) is **revise**.
- W5. Cost: pr11 against main, three alternating fresh-process repeats on the 8 PPW / 12 layer job at O, with the thin-gap
  pair count recorded. Accept if the median is within 3% or inside main's range.

## 3. Then, and only then, Codex's tables

Cross-check `RESULTS.md`: their 995-pair sweep counts against mine, their five-body whole-job fields (rescored from the
archived arrays where present) and their whole-job cost. Look for an in-range return outside their own thresholds.

Not planned: Windows (I will read their CI run's conclusion if reachable, not rerun it); the 32 GB desktop.
