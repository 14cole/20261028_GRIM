# GHOST 2-D — independent review of PR #49 (sheet + dielectric), PR #48 and PR #50

Date: 2026-12-13
Reviewed commits (none modified, none merged):

| PR | Branch | Commit | Verdict |
|---|---|---|---|
| #49 | `ghost-2d/sheet-dielectric` | `d774abc5ff2f19be0fbf980eb5518151ad065d20` | **APPROVE WITH CONDITIONS** |
| #48 | `ghost-2d/sheet-pec-combined` | `553c511c967987d6c9bcad3f0f3996f7ac2c808d` | **APPROVE** |
| #50 | `ghost-2d/compression-diagnostics` | `c83b7e5020a0922c4c3cf3f54822e6add56f0814` | **APPROVE** |

Base: main `02da00fc074f59e604cbffa949520408caa855e1`.
Host: Linux x86-64, 4 cores, ~15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1.
Windows: not run by me. I only confirmed through the GitHub API that the
`windows` CI job succeeded on all three heads (runs 49036794861, 49037926426,
49037948227).

No Critical or High findings. The new formulation in PR #49 is mathematically
sound and matches independent references to 1e-4 … 1e-6 in every case I could
build a trustworthy reference for, with one exception that is the main
finding: **TE (VV) accuracy stalls when a card ends on a high-permittivity
body, and the mesh certification under-reports that error by up to 7×.**

---

## 1. PR #49 — formulation check

### 1.1 What the code solves (my own derivation, not the PR text)

Time convention e^{+jωt}; u = E_z (TM/HH) or H_z (TE/VV); p = μ_r (TM) or
ε_r (TE) for each body.

* Bodies: u continuous, ∂n u_ext = (1/p) ∂n u_int.
* Sheet, TM: u continuous, [∂n u] = j k0 (η0/Zs) u  → single-layer current.
* Sheet, TE: ∂n u continuous, [u] = η0/(j k0 Zs) ∂n u → double-layer jump.

Representation (`twod/formulations/sheet_dielectric.py`):
exterior field = (D + ikS) on each body boundary + sheet layer; interior field
of each body = S at k1 on that body only. I checked the tile assembly
(lines 123–166) term by term against these conditions, including the jump
signs for clockwise loops, the 2/support row scaling (line 111) and the k0
column scaling (line 114). No sign or factor error found.

### 1.2 Uniqueness

Exterior combined layer (Brakhage–Werner) plus interior single layer: a
homogeneous solution gives zero exterior field, then the interior single
layer has zero Cauchy data jump mismatch only if its density vanishes — the
argument does not depend on k1 being real. No fictitious resonances expected,
and none found: 131-point sweep 0.4–3 GHz over lossless ε = 12 and ε = 9/μ = 2
bodies, condition estimate ≤ 2.84e4 throughout (`raw/sweep.log`).

### 1.3 Junction / edge conditions

* TE: the jump [u] belongs to H̃^{1/2}(sheet), so it must vanish at *every*
  sheet end, free or attached. Pinning it to zero (lines 162–163) is the
  conforming choice. No additional junction or charge condition is required.
* TM: sheet current is finite and unconstrained at the ends; no singularity
  at the junction.
* Local singularity exponent, TE, card perpendicular to a flat face:

      ν = (2/π) · atan(|ε|^(-1/2))

  ε = 1 → 0.5; 2.2 → 0.377; 3.4 → 0.316; 12 → 0.18; 40 → 0.10; 100 → 0.064.
  My FEM jump profile fitted 0.3168 (theory 0.3163) and 0.3772 (0.3771).
  This formula is not in the PR documentation and it drives Finding A.

---

## 2. Independent validation of PR #49

References are mine: an analytic series for concentric cases (`scripts/ref.py`)
and a Q2 finite-element solver with PML, graded towards sheet ends, with
split nodes for the TE jump (`scripts/fem.py`). FEM self-convergence: TM ≈ 1e-6,
TE ≈ 3e-6 after extrapolation in grading depth. Errors below are relative,
max over 5 angles, complex amplitudes.

| Check | TE (VV) | TM (HH) |
|---|---|---|
| Circular card around dielectric cylinder, 6 material/impedance cases, 384 chords, vs series | 1e-6 … 2e-4 | same |
| Bridge (card between two bodies), P1 n = 3 → 128, vs FEM | 2.3e-3 → 3.6e-5 | 6.2e-4 → 6.2e-7 |
| Bridge P2 n = 32 / P3 n = 16 | 5.6e-6 / 6.3e-5 | 1.5e-6 / 2.4e-6 |
| One end attached / both free | 4.0e-5 / 2.7e-6 | 1.2e-6 / 1.6e-6 |
| Card ends on body corner (one / both ends) | 2.5e-5 | 1.3e-6 |
| Zs = 5+2j / very high / −200j / +300j | 7.8e-5 / 3.5e-6 / 3.7e-5 / 1.4e-4 | 1.9e-5 / 1.1e-6 / 1.4e-6 / 1.4e-6 |
| Magnetic lossy bodies | 8.5e-5 | 4.9e-6 |
| 0.1 GHz / 3 GHz / 6 GHz (6 GHz FEM-limited) | 4.1e-5 / 2.8e-5 / 7e-5 | 3.9e-7 / 9.3e-6 / 1.4e-4 |
| Two cards, different Zs | 2.9e-5 | 2.1e-6 |
| Three bodies, two cards (FEM-limited) | 4.6e-4 | 1.7e-6 |
| Zs → ∞ vs dielectric-only path, n = 128 | 1.2e-5 | 3.8e-6 |
| ε → 1 vs sheet-only path, n = 128 | 4.1e-6 | 4.9e-6 |

Codex's stored FEM reference in `tests/test_twod_sheet_dielectric.py` differs
from my converged FEM by 8.5e-4 (TE) and 1.4e-4 (TM) — it is *less* accurate
than GHOST. The test tolerance (0.0015) still holds. Better values are in
`raw/fem_references.json` and section 8.

Physics self-checks (oblique polyline, curved and straight cards;
`raw/phys.log`, `raw/phys2.log`):

* Reciprocity: 4–6e-5 (n = 8), 1.3–1.7e-5 (n = 16).
* Card reversal, translation, 30° rotation, ×2.5 scale at f/2.5, inches:
  1e-15 … 3e-14.
* Energy balance, lossless bodies + reactive card: defect 1e-4 (n = 8) →
  ≤ 8e-6 (n = 32). Resistive card / lossy bodies always absorb (positive).
* Densities vs FEM (bridge, 46°): TM E_z on card max error 4.6e-3 → 8.9e-4
  (n = 8 → 64); TE jump max 1.5e-2 → 5.4e-3; end values exactly 0.
* CSV impedance + material tables over frequency = separate constant runs
  to 2.5e-15; out-of-range frequency rejected.

---

## 3. Findings — PR #49

### A. (Medium, new exposure) TE error floor at high-permittivity junctions; certification is optimistic

Where: `twod/geometry.py:950` (`SHARP_GRADING_MIN_PANEL_M = 1.0e-7`), applied
in `_sharp_grading_levels` (~line 1033); estimate in `runs/quality.py:61–62`
(Richardson with assumed order p = 1).

Why: the TE jump behaves as d^ν near the junction (section 1.3). Geometric
grading resolves it only down to the smallest panel h_min, leaving an error
∝ h_min^(2ν). With ν = 0.10 (ε = 40) and h_min fixed at 1e-7 m the error is
large and *does not change* under mesh refinement or higher order, because
the floor is absolute. Successive refinements then agree with each other, so
the Richardson estimate reports a small number for a wrong answer.

Fixed-mesh TE error vs FEM (`raw/cases.log`, `raw/cases2.log`):

| Body permittivity at junction | ν | TE error | Notes |
|---|---|---|---|
| 2 – 3.4 | 0.32–0.38 | 4e-5 … 1e-4 | fine |
| 12 / 9 | 0.18 | 3.4e-4 | P1 n = 16…128 unchanged; P2 2.3e-4; P3 1.8e-4 |
| 4 − 20j | — | 6.0e-3 | |
| 40 | 0.10 | 1.25e-2 | P2 1.0e-2; P3 8.6e-3; successive P1 change only 5e-5 |
| 100 | 0.064 | 1.4e-2 | |

Production adaptive certified runs (`raw/cert.log`, `raw/cert3.log`) — all
passed:

| Case | True TE error | Certified estimate | Under-report |
|---|---|---|---|
| ε = 40 | 1.27e-2 (0.087 dB) | 1.78e-3 | 7.1× |
| ε = 100 | 1.32e-2 | 2.06e-3 | 6.4× |
| ε = 4 − 20j | 5.6e-3 | 1.87e-3 | 3.0× |
| ε = 12/9 | 3.2e-4 | 1.34e-4 | 2.4× |
| ε ≈ 3 (two cases) | 9.7e-4, 7.2e-4 | 1.2e-3, 8.6e-4 | honest |

TM is unaffected everywhere (≤ 2.5e-4, estimate conservative).

Root-cause proof (`raw/floor.log`, floor changed in memory only, n = 32):

| Floor (m) | ε = 40 | ε = 12/9 | ε ≈ 3 |
|---|---|---|---|
| 1e-5 | 3.16e-2 | 1.69e-3 | 8.1e-4 |
| 1e-6 | 2.0e-2 | 7.7e-4 | 2.3e-4 |
| 1e-7 (shipped) | 1.26e-2 | 3.45e-4 | 9.9e-5 |
| 1e-8 | 7.2e-3 | 1.37e-4 | saturated |
| 3e-9 | 6.2e-3 | 1.09e-4 | saturated |

Condition number and residual do not move. Aitken extrapolation over the
floors (1e-5, 1e-6, 1e-7) reduces ε = 40 from 1.26e-2 to 5.3e-4 and ε = 12/9
from 3.45e-4 to 4.9e-5.

The same mechanism exists on main for any sharp dielectric wedge; PR #49
makes it much more visible because the sheet junction exponent is smaller
than wedge exponents for the same ε.

Recommended (in order of value):
1. Minimum, before the PR leaves draft: when a TE sheet end lands on a body
   with small ν (say ν < 0.25, i.e. |ε| ≳ 6) emit a warning and do not
   present the certified TE estimate as reliable (inflate, or mark
   "junction-limited"). Document the ν formula and this limit.
2. Better: three-floor Aitken extrapolation for TE in that situation, or
3. Best: one singular basis function d^ν on the junction panels.
4. Make the floor relative to wavelength/feature size instead of absolute
   metres (also restores exact scale invariance at fine meshes).

For ε ≈ 2–4 (typical radome/foam/PTFE use) the effect is ≤ 1e-4 and needs no
action.

### B. (Low–Medium, new) Narrow air gap between a card end and a body, TE

A card end that stops *near* a body (not on it) gets no near-contact
grading. The physics genuinely depends on the gap (FEM: 3.5e-2 at 1 mm,
7.7e-3 at 0.1 mm, 1.8e-3 at 10 µm, 4.1e-4 at 1 µm, ∝ δ^0.63), so the user's
drawing matters. GHOST error (n = 64): 2.4e-5, 9.3e-4, 3.0e-3, 3.9e-3 for
those gaps; convergence is very slow. Certified runs with 10 µm / 1 µm gaps:
true error 8.6e-3 / 9.7e-3, estimate 2.4e-2 — honest, so this is a cost
issue, not a wrong-certificate issue. Gaps ≤ 1e-9 m are welded as attached.
Recommend: document; optionally warn when a sheet end is within a small
fraction of a panel from a body.

### C. (Medium, efficiency only) Operators assembled in six separate passes

`sheet_dielectric.py:139–145, 157–160` call `oracle.primitive` once per
operator (K, S, W, K′ at k0; S, K′ inside), and `compressed/coefficients.py:59–83`
runs one quadrature pass each. Profile (`raw/prof1.log`): 85 % of dense time
is in those passes (K 20 %, K′ 21 %, W 18 %, S 15 %, interior K′ 14 %,
interior S 11 %). Body blocks are recomputed for each polarisation.
Result: 2.2–3.8× slower than the existing dielectric path on the same
bodies without cards.

1 thread, two-blob scene with two cards (`raw/prof2.log`):

| Unknowns | Dense time / peak | Compressed time / peak | Rank |
|---|---|---|---|
| 1,411 | 6.6 s / 193 MiB | 9.4 s / 150 MiB | — |
| 2,769 | 20.0 s / 378 MiB | 21.4 s / 202 MiB | — |
| 5,489 | 65.6 s / 1,074 MiB | 51.5 s / 328 MiB | 66–68 |
| 10,923 | 262.9 s / 3,836 MiB | 132.7 s / 647 MiB | 92–93 |
| 21,790 | not run | 369.8 s / 1,532 MiB | 119–121 |

Memory forecasts were conservative in every run (1.03–2.8× actual, never
under). Compressed vs dense: 3e-12 … 5.1e-11. 4 threads vs 1: compressed
bit-identical, dense 2e-13. Recommend fused S+K and W+K′ kernels and sharing
body blocks across polarisations (expect 2–4×). Optional follow-up; not a
merge condition.

### D. (Low) Stored FEM reference in the PR's test is 8.5e-4 off (TE)
Replace with the values in section 8, or keep and note its accuracy.

### E. (Low, pre-existing) Linear impedance taper converges slowly in TM
30−10j → 600+100j taper: TM 2.2e-3 (n = 16), 8.3e-4, 2.6e-4 (n = 64); P2 no
better. Main's sheet-only path shows the same (element-centre sampling of Z).

### F. (Low, pre-existing) Material flags on the air side are silently ignored
e.g. body `3 n 0 1 2` or sheet `1 n 10 1 0`: accepted, air used. Same on main.

### Topology rejection (all correct, clear messages — `raw/reject.log`)
Rejected: unsplit dielectric edge under a card end, card overshooting into a
body, card inside a body, crossing cards, card lying along a face, nested
bodies, counter-clockwise body, open TYPE 3, two cards at one vertex,
T-junction of cards, added PEC strip, zero impedance, negative resistance.
Accepted (and validated): corner contact, both ends on the same body, gaps.

### Regression
24 existing cases, dense and compressed: PR #49 bit-identical to main.
Suites: main 56, #48 59, #49 61, #50 59, local three-way merge 67 — all pass;
the merge gives identical sheet+dielectric results to #49 alone.

---

## 4. PR #48 — sheet + PEC combined field: APPROVE

* Dense results bit-identical to main.
* Compressed vs dense, `sheet_pec`: 3 GHz 6.4e-13 (main 8.35e-5); 9 GHz,
  4,950 unknowns: 1.5e-12 (main 1.16e-4); condition 2.5e5 → 1.15e4.
* PEC circle inside a circular card vs my analytic series, off resonance and
  exactly at four interior resonances, both sheet orientations: ≤ 1e-5.
  Compressed condition equals dense (97–198); main's compressed was 2e4–4e5.
* Bistatic compressed P1 now works (4.4e-5 / 2.3e-5 vs series). P2 bistatic
  and open PEC strip + card are still rejected with clear messages.
* Cost: +27 % time at 1,967 unknowns, +17 % at 4,950; memory unchanged.

## 5. PR #50 — compression diagnostics: APPROVE

* Forced hierarchical rejection now emits a `RuntimeWarning`; result correct
  (5.8e-15), gate passes.
* Tight mode: backward error 1.0e-12 → 9.5e-14, field error 2.5e-10 →
  3.2e-11, +33 % time, +3 % memory.
* Default behaviour bit-identical to main.
* `egg_coat` cases still fail the condition gate in both modes (pre-existing).
* Not re-run: the 34/47 GHz benchmark quoted in the PR.

---

## 6. Not verified

* Windows / macOS execution by me (CI status only). GUI.
* Oblique, curved or acute junctions against an independent reference
  (only reciprocity, energy, invariance, self-convergence). The ν formula is
  derived for a card perpendicular to a flat face.
* More than 21,790 unknowns; dense above 10,923. GPU. BoR.
* Bodies touching each other (my probe script was faulty; not re-run).
* Bodies sharing one material flag (covered only by Codex's own test).

## 7. Reproduce

Scripts expect worktrees of the commits above; pass the worktree root.

    git worktree add --detach /tmp/p49 d774abc5ff2f19be0fbf980eb5518151ad065d20
    cd audits/claude-2026-12-13/ghost-2d-pr48-49-50-review/scripts
    python t_conc.py   /tmp/p49      # analytic concentric cases
    python t_bridge.py /tmp/p49      # bridge convergence (then compare with fem_bridge)
    python t_cases.py  /tmp/p49      # variants incl. high-permittivity
    python t_cert.py   /tmp/p49      # certified estimate vs truth
    python t_floor.py  /tmp/p49      # grading-floor root cause
    python t_reject.py /tmp/p49      # topology rejection
    python t_phys.py   /tmp/p49      # reciprocity, invariance, energy
    python prof_ops.py /tmp/p49      # operator profile
    python t_pec.py    <p48 root>    # PR #48 resonance checks

Some scripts contain the scratch paths used during the review; adjust the
path constants at the top. FEM references: `fem_mono.py` (several minutes
each; set `OMP_NUM_THREADS` ≤ 3).

## 8. Better reference for the PR #49 bridge test (1 GHz, Zs = 120 − 35j)

    TE: -1.40047386+0.65622264j, -1.50801766-1.15417549j, 2.31354906-4.09129369j,
        -1.40657485+0.60860689j, -1.34758776+0.12228203j      (~1e-5)
    TM:  0.24806973+0.21009808j,  1.60038779+0.23183032j, -2.88088962+3.04594544j,
         2.37783605-1.23356908j,  1.25430565-2.14770898j      (~1e-6)

Other FEM references: `raw/fem_references.json`. Geometries: `geo/`.
