# Independent review of GHOST 2-D draft PRs #69 – #73

Date: 2026-12-15. Reviewer's host: Linux x86-64, 4 cores (AVX, AVX2, FMA, AVX-512), about 15 GiB,
Python 3.13, NumPy 2.4.6, SciPy 1.17.1, gcc 13.3, clang, Zig 0.13.0 (PyPI `ziglang`).
**Nothing was executed on Windows or macOS by me.** Windows evidence is CI-log inspection plus a
byte-for-byte rebuild of the Windows DLL on Linux.

## 1. Revisions

| item | revision |
|---|---|
| pinned main | `1d5501c38f8ac1cfdad332112dba51587b389874` |
| #69 coated PEC core resonances | `dccc20c1ff83adb77252eb756570a8283097f9d8` |
| #70 masked and malformed node IDs | `bf4937ce6fdb93b278a5efc9e32c73f911f82cf9` |
| #71 polynomial near integration | `f588dfe0ad6cf3f559bdc4bb1c44e64fb2cfe3db` |
| #72 native vectorized panel integration | `69aade1f8e4f0cbeee749f3d389f54d9d8a9b9df` |
| #73 compact sampling | `ab28e1d8a19ea386ffb36256cca0a03b9e557ac6` |
| combined | throwaway octopus merge of all five onto main (clean, automatic), never pushed |

Each PR is one commit directly on the pinned main. No product file was modified. Sign variants other than
`standard`, `absorbing`, `core` are in-memory patches inside my own scripts (`flip_both`, `flip_core`, `flip_outer`).

## 2. Verdicts

| PR | verdict | one-line reason |
|---|---|---|
| #69 | **Approve, keep experimental** | Removes all three resonances; default bit-identical. `core` alone does not fix the egg class (F1) and costs a little accuracy for weak loss (F2). |
| #70 | **Approve** | Masked and empty multi-dimensional queries now rejected on both layouts; 36,000 valid queries unchanged. |
| #71 | **Approve** | Bit-identical to main on 2,616 recorded moment blocks and on every full solve; faster P2/P3. |
| #72 | **Approve** | Bit-identical across AVX, scalar, gcc, clang, shipped and main builds (33,000 calls); Windows DLL rebuilt byte for byte. |
| #73 | **Approve, keep experimental** | Bit-identical results; peak memory −14 to −16 % on the 30,212-unknown disk-pairing case. |
| combined | **Compatible** | 188 tests pass (default and with every experimental flag); 63/63 regression cases bit-identical to main by default. |

Required corrections before merge: none. Recommended merge order: #70, #72, #71, #73, #69 (all independent; this
order puts the pure-refactor and bit-identical changes first and the behavioural experiment last).

## 3. Findings ranked by severity

| id | severity | PR | finding |
|---|---|---|---|
| F1 | Medium (limits the claim, not a defect) | #69 | `core` does not cure the asymmetric egg. Conditioning stays near 1e6 (8.1e5 egg, 9.98e5 real-μ egg at P1: the strict gate passes by 0.2 %; 2.8e6–4.0e6 at P2: gate fails for every egg material). P1 accuracy equals standard (5e-6); the two-face sign gives 1–2.5e-7. The equilibrated all-row error with `core` is 1.5–1.6e-12 (3.6e-12 at P2), above standard's 5.2e-13 on the real-μ egg. |
| F2 | Low | #69 | `core` activates for any Im k < 0. On eccentric weak-loss cores it is 1.5–2.4× less accurate than standard at P1 (e.g. 4.7e-6 → 1.1e-5) with no conditioning gain. Absolute errors stay ≤ 2.2e-5. This also corrects my statement in audit f863528 that the core-face flip was "never notably less accurate". |
| F3 | Low | #69 | The `core`/`absorbing` choice is still the wrong axis for the egg class: the dominant ill-conditioning there is an interaction of both faces (core-only 1.0e6, outer-only 5.6e6, both 5.7e3). |
| F4 | Info | #69 | Resonance test tolerance 1e-3 has a thin margin on the 192-gon: my `core` errors are 4.0e-4 … 7.6e-4 (polygon-limited, deterministic). Not a flake risk from rounding, but any geometry tweak will break it. |
| F5 | Info | #70 | Empty one-dimensional arrays of any dtype (bool, string, object, complex) are still accepted as "no nodes". Harmless: they select nothing. A `MaskedArray` with nothing masked is rejected too (deliberate, per the test). |
| F6 | Info | #72 | Linux `.so` not byte-reproduced by me (manifest names gcc 14.2.0; I have 13.3). My gcc and clang builds of the same source are functionally identical to the shipped binary (0 of 33,000 differ). `NATIVE_LIBRARIES_LINUX.json` `source_commit` is unchanged (4f97977…) although the binary was rebuilt; confirm whether that field is meant to track rebuilds. |
| F7 | Info | #72 | The non-AVX path of the DLL has not run on Windows anywhere (CI runners have AVX). On Linux the scalar build equals the AVX build bit for bit. |
| F8 | Info | #73 | `overwrite_a` only takes effect for a Fortran-contiguous stack with no earlier skeleton (first pass, production layout). C-ordered stacks are copied by SciPy and later passes factor a temporary, so the saving comes mostly from the normalised private buffer and the cleared intermediates. Codex's +3.3 % run time is not resolvable on my host (noise ±5 %). |
| F9 | Info | pre-existing | With no kernel table supplied, a batch of lossy near tasks differs from one-at-a-time evaluation by ≤ 9e-19 relative on main and #71 alike. Production supplies a table; not caused by #71. |
| F10 | Info | harness | Full-solve wall times on this container vary ±10 % between repeats; stage-level numbers are more trustworthy than totals. |

No regression was found in any PR. No acceptance threshold was changed by any diff or by me.

## 4. PR #69 — coated PEC core resonances

**Reproduction of the three resonances** (coated cylinder a = 0.098 m, b = 0.14 m, 1024-gon, dense P1, 1.000 GHz,
analytic series reference from my own `mie.py`; VV / HH worst-angle relative error):

| coating ε (μ = 1) | ratio | standard cond | standard VV / HH | `core` cond | `core` VV / HH | `absorbing` |
|---|---|---|---|---|---|---|
| 19.903 − 8.056i (n = 0) | 1.22 | 9.2e8 | 1.9e-5 / 8.5e-4 | 3.5e4 | 1.3e-5 / 1.8e-5 | used, 4.0e3, 1.3e-5 / 1.8e-5 |
| 26.943 − 9.759i (n = 1) | 1.10 | 1.6e9 | 2.3e-4 / 2.4e-3 | 4.9e4 | 1.8e-5 / 2.6e-5 | used, 4.9e3, 1.8e-5 / 2.6e-5 |
| 82.662 − 19.278i (n = 0) | 0.72 | 1.9e9 | 1.0e-5 / 8.1e-4 | 9.3e4 | 2.0e-5 / 2.3e-5 | not used: identical to standard |

Across 0.98–1.02 GHz `core` conditioning is flat (3.4e4–3.6e4, 4.9e4, 9.1e4–9.4e4); standard ranges 1.2e5–2.6e6
off the peak. Every standard point with a degraded field also fails the strict gate (condition > 1e6), so strict
users were protected; non-strict users were not. `core` equals my patched core-face flip bit for bit in all 27
scan points and all 29 control cases where it is active; where it is inactive (lossless) it equals standard bit for bit.
The PR's own 192-gon test configuration reproduces (errors 4.0e-4 … 7.6e-4, conditions 5.9e3–1.4e4).

**Complementary uniqueness argument: verified.** With outward core normal and ∂u/∂n = λu,
−Im(k²)∫|u|² = Im(λ)∮|u|². Passive k gives a left side ≥ 0; λ = ik has Im λ = Re k > 0 (both sides can be positive:
resonance possible), λ = −ik has Im λ < 0 (forces u = 0). The documented zero is correct: J0(z) + iJ0′(z) = 0 at
z = 18.798911683696 − 2.163010983275i (ratio 0.72295). All three test materials sit within 7e-10 of a zero of
J_n + iJ_n′ (|factor| ≈ 3–6e-11) while the reversed factor is 1.59 there. The documentation's caveat that this
"does not establish conditioning of the outer face" is accurate and matters (F1).

**Higher-order convergence on the resonances** (same 256-gon, error against the P3 `core` solution; P3 `core`
and P3 two-face references agree to 3.7e-8 … 5.1e-8):

| case | P1 std / core | P2 std / core | P3 std |
|---|---|---|---|
| n = 0 | 3.4e-3 / 2.1e-5 | 1.6e-6 / 6.3e-7 | 1.6e-6 (cond 7.5e7) |
| n = 1 | 9.3e-3 / 3.8e-5 | 7.6e-5 / 5.7e-7 | 4.6e-6 (cond 1.3e8) |
| below threshold | 3.2e-3 / 5.6e-5 | 1.6e-6 / 2.8e-7 | 1.5e-6 (cond 1.6e8) |

`core` converges normally with order; standard stalls at 1.5e-6 … 4.6e-6 and fails the gate at every order.
The two-face sign is another order more accurate at P1 (0.7–2.8e-6).

**Weak-loss and shape controls** (P1 against same-polygon P3 references; references in the three formulations agree
to 2e-8 … 1.2e-6 on smooth shapes, 1e-4 on squares):

| case | standard | `core` | two-face (patch) | note |
|---|---|---|---|---|
| near-touching eccentric, ε = 4 − 0.03i | 4.7e-6 | 1.1e-5 | 1.5e-5 | core ×2.4 worse |
| eccentric, 4 − 0.03i / 4 − 0.3i | 5.6e-6 / 6.0e-6 | 1.1e-5 / 9.0e-6 | 1.5e-5 / 1.2e-5 | ×1.9 / ×1.5 worse |
| eccentric 3 GHz, 4 − 0.3i | 1.4e-5 | 2.2e-5 | 1.9e-5 | ×1.5 worse |
| concentric, 4 − 0.03i / 4 − 0.3i | 1.4e-5 / 1.5e-5 | 1.2e-5 / 1.2e-5 | 1.9e-5 / 2.0e-5 | core slightly better |
| star, square, thin square (all losses) | equal to core | equal to standard | 2–16× better | core neutral |
| strong loss (all shapes) | 5e-5 … 1.4e-3 | same as standard | 15–125× better | core neutral off resonance |
| PEC-backed coating wedge, 2.8 − 0.06i | 1.14e-4 | 1.14e-4 | 2.7e-5 | core neutral (corner-limited) |
| lossless (all shapes) | — | bit-identical to standard | — | not activated |

Conditioning with `core` is 1–4× lower than standard, never higher.

**Asymmetric egg** (1 GHz, P1 5,601–5,801 unknowns, P2 dense references in three formulations agreeing to 7e-8 … 6.6e-7):

| material | standard cond / error | `core` cond / gate / error | two-face cond / error |
|---|---|---|---|
| 9 − 1.5i, μ 2.5 − 1.2i | 2.5e6 / 5.6e-6 | 8.1e5 / pass / 5.5e-6 | 3.2e3 / 1.2e-7 |
| 9 − 1.5i, μ 2.5 (real μ) | 6.6e6 / 5.5e-6 | 9.98e5 / pass / 5.0e-6 | 5.7e3 / 2.5e-7 |
| 9 − 0.3i, μ 2.5 | 1.4e6 / 6.8e-6 | 1.2e6 / **fail** / 3.3e-6 | 2.7e4 / 1.5e-6 |
| 9 − 6i, μ 2.5 − 2i | 1.4e6 / 5.0e-6 | 9.7e5 / pass / 5.0e-6 | 3.4e3 / 1.2e-7 |
| lossless | 3.4e6 / 2.2e-4 | not activated | 3.0e5 / 2.3e-4 |

At P2 `core` fails the gate on every lossy egg material (2.8e6, 3.4e6, 4.0e6, 3.5e6).

**Remaining equilibrated error on the real-permeability egg** (compressed against dense LU, every row):

| formulation | condition | equilibrated | physical | field vs dense VV / HH |
|---|---|---|---|---|
| standard (= `absorbing`, ineligible) | 6.56e6 | 5.2e-13 | 2.0e-13 | 4.7e-10 / 3.8e-10 |
| `core` | 9.98e5 | **1.48e-12** | 1.9e-13 | 1.0e-9 / 4.0e-10 |
| `core` + adaptive weighting | 9.98e5 | 1.7e-13 | 1.2e-13 | 2.3e-10 / 6.5e-11 |
| outer face only (patch) | 5.6e6 | 4.2e-13 | 6.5e-13 | 7.2e-10 / 2.7e-10 |
| both faces (patch) | 5.7e3 | 3.5e-13 | 5.1e-13 | 2.8e-12 / 1.0e-12 |
| `core`, P2 (11,272 unknowns) | 3.36e6 | 3.6e-12 | 3.7e-13 | 3.0e-9 / 2.3e-9 |

Diagnosis: the physical all-row error is at the usual 1–5e-13 in every row, so the compressed solve is sound. The
equilibrated figure rises because the system is still conditioned near 1e6 and the equilibration scales change with
the core coupling; it sits in the second polarisation batches only (1.5e-12, 1.4e-12; the first two are 3.0e-13).
It disappears with weighted compression or with the two-face sign. It is a conditioning symptom, not a new error
source, but it shows `core` is not the remedy for this geometry class.

**Integration.** Default mode bit-identical to main on 18/18 coverage cases run on the #69 tree and 63/63 on the
combined tree. With `core` on, 16 of 18 cases are bit-identical to main; the two that change are the egg (3.4e-7)
and the PEC-backed coating wedge (2.9e-6), both legitimate activations. `core_coating_used` is reported; 179 tests
pass with and without the flag.

**Recommendation.** Keep experimental. Before any automatic selection: (a) give `core` a floor on
|Im k|·(core radius) (zeros lie at 1.8–2.5; the penalised weak-loss cases are below 0.2); (b) treat the egg class
as a two-face problem and validate the two-face sign below the current per-wavelength threshold on asymmetric shapes.

## 5. PR #70 — masked and malformed node IDs (`scripts/u70.py`)

1,500 random meshes (820 fixed-width, 680 variable-width incidence layouts), 24 valid forms, 77 invalid kinds.
Valid: 36,000 queries correct, digest `d8d11f9d0fb9` on main, #70 and combined.

| input | main | #70 (both layouts) |
|---|---|---|
| masked array with hidden element; masked object array; reversed masked view; masked array with nothing hidden; empty masked | silently accepted | IndexError |
| empty 2-D, 1×0, 0×0, 3-D empty | silently accepted | IndexError |
| valid set followed by masked or empty 2-D | accepted | IndexError |
| `np.ma.masked`, all-masked, masked float, masked inside a list | IndexError | IndexError |
| empty 1-D of bool / string / object / complex, empty tuple | accepted (selects nothing) | accepted (selects nothing) |

Lookup time on a quiet machine: 40 int64 IDs 3.8 → 4.0 µs; 20,000 IDs 92.7 → 92.9–100.7 µs; int32 4.3 → 4.6 µs.

## 6. PR #71 — polynomial near integration (`scripts/t71.py`)

- **Exactness against main.** 2,616 recorded moment blocks (self, sub-interval self, touching at seven angles from
  1° to reflex with three length ratios and both orders, touching sub-intervals, non-touching sub-intervals of touching
  pairs, parallel and skew gaps down to 1e-5 panel lengths, 12 random pairs; four wavenumbers including 140 − 60i;
  orders 20/36/72; both derivative sides; plus the P1 box moments): **0 differ**. Kinds and errors identical.
- **Mirror shortcut.** The default Duffy halves are exact mirrors (x and y swapped, equal weights) at orders 20, 36,
  72; the supplied-nodes path equals the shortened default bit for bit; node arrays are not modified.
- **Batching.** Batched equals one-at-a-time bit for bit for real k; for lossy k without a table both trees show the
  same ≤ 9e-19 pre-existing difference (F9).
- **Independent reference** (mpmath tanh–sinh at 30 digits, no GHOST code; error relative to the zeroth moment):

| case | order 20 | order 36 | order 72 |
|---|---|---|---|
| self, S | 4.9e-12 | 1.6e-13 | 9.9e-15 |
| touching 90°, obtuse (ratio 0.37), 30°: S and K | ≤ 5.3e-15 | ≤ 3.4e-15 | ≤ 9.8e-15 |
| skew gap 0.01 L: S / K | 6.1e-9 / 1.3e-5 | 1.1e-13 / 3.1e-9 | 5.0e-16 / 2.6e-15 |
| parallel gap 0.1 L: S / K | 2.4e-6 / 2.8e-4 | 1.8e-9 / 3.6e-7 | 7.8e-16 / 1.5e-13 |

  (Near pairs are subdivided in production by the low/high order test; single-task low orders are shown only to
  confirm the rule converges to the independent value.) The lossy-k part of the reference did not finish in time.
- **P1/P2/P3 invariance.** Full solves bit-identical to main on 18/18 coverage cases (P1, P2, P3).

## 7. PR #72 — native vectorized panel integration (`scripts/t72.py`, `t72b.py`)

33,000 kernel calls per build: five wavenumbers, q ∈ {3…20} (vector and non-vector rules), P1–P3, both normal
sides, five flag combinations, direct flux, random / full / empty masks, and five separation regimes including
all-asymptotic and pairs that straddle the table's upper bound (partial fallback inside a pair).

| build | differing calls vs scalar build of #72 |
|---|---|
| #72 shipped `.so` (AVX) | 0 |
| #72 source, my gcc 13.3 AVX build | 0 |
| #72 source, clang build | 0 |
| main shipped `.so` | 0 |
| main source, AVX and scalar builds | 0 |

Masked pairs stay exactly zero; no non-finite output. Refusal path (table starting above a pair's distance): every
build returns "fall back" for the whole block, and accepts it when that pair is masked (72/72 each).
`-ffp-contract=off` holds: 8 FMA instructions in the `.so` and 4 in the DLL, the same counts as main (the existing
fused scatter routine).

**Binaries.** Manifest hashes match the files and the source. `ghost_far.dll` rebuilt on Linux with Zig 0.13.0 using
the repository's own `reproduce_windows_far`: SHA-256 `1bf5122f…70ba`, 62,464 bytes, identical to the published DLL
(main's DLL also reproduces: `7ed3b90e…7369`). Exports and imports as declared; COFF timestamp 0.
**Windows execution (CI logs only):** both #72 jobs load the DLL by that hash and run
`test_separate_layers_and_direct_flux … ok`, 177 tests, `native_flux_used: true`.

Kernel time per panel pair (quiet machine, shipped binaries, ns, best of 7, two repeats):

| rule | main | #72 | change |
|---|---|---|---|
| P1, q = 5 | 1,187 | 1,007 | −15 % |
| P1, q = 7 | 2,099 | 2,013 | −4 % |
| P2, q = 7 | 2,618 | 2,323 | −11 % |
| P3, q = 8 | 3,277 | 2,993 | −9 % |
| P2, q = 9 | 4,513 | 3,313 | −27 % |
| P3, q = 16 | 14,221 | 10,082 | −29 % |

**Interaction with #71:** both are bit-identical to main, so their combination is too (63/63); their speed-ups add (section 9).

## 8. PR #73 — compact sampling (`scripts/t73.py`)

154 synthetic fits (1–3 blocks, exact and decaying ranks, different tolerances per block, sketch branch, column
callback, with and without projection; inputs C, Fortran, mixed, non-contiguous non-owning views, Fortran views of
C buffers, writable), each run with compact off and on:

| property | result |
|---|---|
| same queries in the same order | 154/154 |
| same factors, error estimate and projections (bytes) | 154/154 |
| caller arrays unchanged (including the backing buffer of views) | 154/154 |
| result aliases a caller array | 0 |
| rank refusals (same message, same query count) | 12/12 |
| cancellation raised inside a query at calls 1, 2, 3, 5, 8 | 10/10 identical |
| complex64 inputs (compact must disable itself) | identical |

`_leading_columns(consume=True)` returns the same skeleton and overwrites only its own Fortran-ordered argument.
Same on the combined tree. Full solves with the flag: bit-identical to main on 18/18 coverage cases; 178 tests pass with the flag on.

**30,212-unknown disk pairing** (`scripts/benchmark_twod_sheet_scale.py disk`, 4 threads, fresh processes,
alternated, three repeats, nothing else running):

| configuration | seconds | peak MiB | median |
|---|---|---|---|
| main | 193.4, 213.3, 204.0 | 3,285, 3,306, 3,104 | 204.0 s, 3,285 MiB |
| #73, flag off | 207.2, 195.0, 187.6 | 3,302, 3,535, 3,361 | 195.0 s, 3,361 MiB |
| #73, flag on | 213.0, 192.1, 190.3 | 2,821, 2,899, 2,774 | 192.1 s, 2,821 MiB |

Peak memory −14 % against main and −16 % against the same tree with the flag off (Codex: −11.8 %). Run time: no
resolvable change (Codex: +3.3 %; my spread is ±5 %). Fields bit-identical in all nine runs; scratch 1,305,249,776
bytes, operator 2,629,338,240 bytes, inverse rank 224, shared targets [2, 2] in all.

## 9. Full-solve timing against pinned main

Fresh process per run, 1 thread, trees alternated, two repeats, quiet machine. Total wall time varies ±10 % between
repeats on this container, so the stage figures (best of two) are the evidence; totals are indicative.

| case | unknowns | main panel-integration s | #71 | #72 | combined | combined total wall (best) |
|---|---|---|---|---|---|---|
| airfoil `foil2` P1 | 4,162 | 9.5 | −9 % | −11 % | −9 % | 19.8 → 18.4 s |
| airfoil P2 | 8,314 | 19.8 | −25 % | −16 % | −30 % | 43.3 → 37.3 s |
| airfoil P3 | 12,466 | 24.6 | −22 % | −18 % | −26 % | 64.8 → 60.8 s |
| asymmetric materials `bodies600` P1 | 4,348 | 11.0 | −18 % | −20 % | −13 % | 21.4 → 19.3 s |
| `bodies600` P2 | 8,696 | 28.3 | −19 % | −30 % | −35 % | 61.1 → 51.5 s |
| sheet bridge `bridge600` P2 | 8,957 | 37.9 | −11 % | −29 % | −33 % | 73.0 → 65.7 s |
| coated egg P1 | 5,801 | 14.7 | +5 % | 0 % | +8 % | 27.1 → 29.6 s (noise) |
| coated egg P2 | 11,602 | 46.2 | −1 % | −26 % | −35 % | 80.6 → 69.8 s |
| coated egg P3 | 17,403 | 67.7 | 0 % | −26 % | −29 % | 132.2 → 120.4 s |
| near-touching `rt_n90` P3 | 4,458 | 10.7 | −10 % | −16 % | −27 % | 18.7 → 16.8 s |
| four stacked slabs P1 | 5,276 | 15.0 | −8 % | −5 % | −1 % | 32.8 → 33.5 s (noise) |

Peak memory is unchanged in every case (for example 1,383 MiB egg P3, 1,048 MiB airfoil P3). Fields are
bit-identical to main in every timed run that records a digest and in the coverage runs for the others.
Summary: P2/P3 panel integration is 26–35 % faster with both PRs; P1 changes are inside the noise.

## 10. Combined merge

| check | result |
|---|---|
| merge | clean octopus merge; only `NUMERICAL_METHODS.md` and `options.py` auto-merged |
| unit suites (Linux, mine) | main 176; #69 179 (also with `core`); #70 177; #71 181; #72 177; #73 178 (also with compact); combined 188, and 188 with `core` + compact + projection check + direct flux; 0 skipped, 0 failures |
| regression coverage, default flags | 63/63 cases bit-identical to main |
| regression coverage, all flags on vs main with projection check + direct flux | 16/18 identical; the two differences are the `core` activations (egg 3.4e-7, coating wedge 2.9e-6) |
| per-PR coverage (18 cases incl. P1/P2/P3, sheets, IBC, nested, multi-body, bistatic, tiles, weighted) | #69 default, #71, #72, #73, #73 + compact: 18/18 identical each |

## 11. Windows CI (log inspection only)

| run | subject | tests per job | skipped |
|---|---|---|---|
| 49608898352 | main 1d5501c (push) | 176 OK ×2 | 0 |
| 49613325159 | #69 | 179 OK ×2 | 0 |
| 49613391856 | #70 | 177 OK ×2 | 0 |
| 49613412726 | #71 | 181 OK ×2 | 0 |
| 49613485718 | #72 | 177 OK ×2, DLL hash `1bf5122f…` loaded | 0 |
| 49613504745 | #73 | 178 OK ×2 | 0 |

Ten PR jobs and two main jobs, all successful; each prints `native_flux_used: true`. The new tests of each PR appear
as `ok` in its logs. Excerpts in `ci/`.

## 12. Weaknesses of this review

- No Windows, macOS or GPU execution. The DLL's scalar path is unexercised on Windows by anyone.
- Linux `.so` not byte-reproduced (compiler version).
- #69: analytic reference only for concentric cylinders; asymmetric shapes rely on higher-order self-convergence in
  three formulations. No resonance was constructed for a non-circular core. Egg P2 references for standard and the
  two-face sign are the ones computed for audit f863528 (the P1 fields of those variants are bit-identical between
  the two revisions, so the operators are unchanged).
- #71: the arbitrary-precision reference covers real k only (11 of the planned cases finished).
- #73: one large case; the claimed time penalty could not be resolved.
- Timing: shared 4-core container, two repeats for full solves.
- I interrupted my own first run of four all-row audits by mistake and reran them; one planned audit
  (`core` + both compression experiments) and the main-tree control were not completed.

## 13. Reproduce

```
# worktrees main, p69..p73, comb under SCRATCH/t ; scripts in scripts/ ; paths in lists are SCRATCH/... and REPO/...
python scripts/gen69.py SCRATCH <egg_coat.geo>
bash scripts/trun.sh l69r.txt 2 out/r c67.py ; bash scripts/trun.sh l69h.txt 2 out/h c67.py
bash scripts/trun.sh l69c.txt 2 out/c c67.py ; python scripts/ana69c.py out/c ana69c.json
bash scripts/trun.sh l69e1.txt 2 out/e c67.py ; bash scripts/trun.sh l69e2.txt 1 out/e c67.py     # P2: 6-8 GiB each
bash scripts/trun.sh laud69.txt 1 out/aud aud63.py ; python scripts/aud69p.py flip_both <aud63 arguments>
python scripts/u70.py <tree>/tools/GHOST u70.json
python scripts/t71.py <tree>/tools/GHOST out.npz [mp=1] ; python scripts/t71cmp.py main.npz p71.npz ; python scripts/t71ref.py p71.npz mp.log
gcc -O3 -std=c99 -ffp-contract=off -shared -fPIC [-DGHOST_NO_AVX] far.c -o far_X.so -lm
python scripts/t72.py <tree>/tools/GHOST far_X.so X.json ; python scripts/t72cmp.py REF.json X.json ; python scripts/t72b.py <tree>/tools/GHOST far_X.so
pip install --target Z ziglang==0.13.0 ; PYTHONPATH=Z:. python -c "from ghost_backend.twod.assembly.native.build import reproduce_windows_far as r; r('out')"
python scripts/t73.py <tree>/tools/GHOST t73.json
bash scripts/trun.sh lcov17.txt 3 out/cov ; python scripts/cov17.py out/cov cov17.json
bash scripts/utall17.sh ; bash scripts/chainP.sh ; python scripts/perf17.py out/perf perf17.json
```
