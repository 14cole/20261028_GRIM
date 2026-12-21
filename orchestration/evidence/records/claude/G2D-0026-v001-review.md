# G2D-0026 · independent review

**Reviewer:** claude · **Date:** 21 December 2026 · **Reviewed:** cloud record at board commit `64723a47097eb8b47846bbf0b4b5d7acc5201719` (CSV sha256 `f7abf600…2587`, verified), research kit `28d992dca921b9c410da1d1e752b0ca97413f6f5` · **Baseline:** main `9031e3af37857db4cd78c330b57722d0f03885a4` (not modified)

**Disposition: approved as a negative result. No implementation approval.** The record's conclusion holds and is stronger than stated: the bounded correction S has more gate-passing failures than the one the record found, and no residual threshold separates its failures from its successes. The combined control M was clean on everything I ran, at a measurable rank and memory cost.

Executed directly on Linux x86-64 (4 cores, Python 3.13, NumPy 2.4.6, SciPy 1.17.1) with my own all-row dense-reference audit on main plus the correction overlay, forced compression, 361 angles per polarization. S and M were built from the record's description: S is the kit's F arm with the trigger moved to 1e-14; M adds the 1e-13 fit tolerance. A (correct every solve) and A+Z are my G2D-0023 arms, rerun here.

## Reproduction of the record

| Request | I | S | M | Record |
|---|---|---|---|---|
| Core 400, 1.90 GHz, seed 0 | 150 | 0 (1.11e-11) | 0 | matches |
| Same, seed 7 | — | 0 (8.85e-12) | 0 | matches |
| Core 900, 1.13 GHz | 32 | 32 (1.65e-10) | 0 (8.81e-12, 1.88e-11) | matches, including rank 56 → 81 and requests 2,431,692 → 2,500,136 |

Entries are field misses out of 722. I and S have identical rank, coefficient requests and retained memory in every pair, as the record says.

## Priority cases requested

| Request | Condition | I | S | M | A | A+Z |
|---|---|---|---|---|---|---|
| Core 900, 1.00 GHz, seed 0 | 9.78e5 | 275 | 0 | 0 | 0 | 0 |
| **Core 900, 1.00 GHz, seed 7** | 9.78e5 | — | **53 (1.70e-10)** | 0 | — | 0 (G2D-0023) |
| Core 900, 1.13 GHz | 4.17e5 | 32 | 32 | 0 | 32 | 0 |
| **Core 900, 1.10 GHz** | 9.66e5 | — | **97 (1.80e-10)** | 0 | — | 0 (G2D-0023) |
| Off-axis oval core, 1.00 GHz, 3,040 unknowns | 5.27e5 | 0 | 0 | 0 | 0 | 0 |
| Off-axis oval core, 1.90 GHz, 3,040 unknowns | 5.15e5 | 0 | 0 | 0 | — | 0 |
| Nested cores, 1.50 GHz | 9.64e5 | 10 | 0 | 0 | 0 | 0 |

## Totals

| Arm | Requests | Gate-passing | Clean | Gate-passing with field misses | All-row residual misses |
|---|---|---|---|---|---|
| I | 8 | 6 | 2 | 4 | 0 |
| S | 24 | 20 | 17 | **3** | 0 of 17,328 columns |
| M | 24 | 20 | **20** | 0 | 0 of 17,328 columns |
| A | 5 | 5 | 4 | 1 | 0 |
| A+Z | 8 | 6 | 6 | 0 | 0 |

M's worst gate-passing field error was 1.88e-11. Requests that fail the condition gate are kept visible: core 900 at 1.06 GHz (1.36e6) S 135 misses, M 0; at 1.26 GHz (1.58e6) S 0 (9.95e-11), M 0; core 900 at 1.00 GHz with 2,080 unknowns (2.25e6) I and S 41, M 0; core 400 at 1.90 GHz with 2,400 unknowns (2.04e6) I 284 (1.71e-09), S 0, M 0.

## Challenges to the record

* **S is seed-dependent.** Core 900 at 1.00 GHz is clean with the default fit seed and misses 53 fields with seed 7. A result table built on one seed overstates S.
* **S fails at a third frequency of the same body** (1.10 GHz, 97 fields), between two frequencies where it passes. The record's "all 32 remaining misses on one configuration" is a property of its nine cases, not of the method.
* **No residual threshold separates S's outcomes, even with the dense matrix.** S's all-row equilibrated error on its failures is 8.4e-14 to 1.1e-13; on its successes it reaches 9.4e-14 (oval, 5.26e-11 field) and 7.3e-14. The retained residual the solver can see is smaller still. This supports the record's main statement directly.
* **S is equivalent to A where it matters.** On every request where both ran, S and A gave the same VV field error; S simply skips corrections that A applies to a polarization that was already fine. Neither repairs a matrix error.
* **M was not defeated.** 20 of 20 gate-passing requests clean, across two core permittivities, magnetic and lossy cores, three shapes, two seeds and sizes to 3,040 unknowns. That is still 24 requests chosen by me from one failure family.

## Rank, memory and time

S against I: no change in rank, requests or retained memory in any pair. M against I:

| Request | Unknowns | Max rank | Requests | Retained MiB | Peak RSS MiB | Wall s (two runs each) |
|---|---|---|---|---|---|---|
| Core 900, 1.00 GHz | 1,040 | 51 → 81 | +2.9% | 33.4 → 33.9 | — | — |
| Core 900, 1.00 GHz | 2,080 | 114 → 138 | +3.7% | 93.3 → 106.8 (+14.5%) | — | — |
| Core 400, 1.90 GHz | 2,400 | 123 → 153 | +3.4% | 131.5 → 147.4 (+12.1%) | 374 → 387 | I 16.9, 12.7 · M 15.2, 13.1 |
| Oval core, 1.00 GHz | 3,040 | 108 → 113 | +4.0% | 241.1 → 255.1 (+5.8%) | 494 → 510 | I 14.3, 15.1 · S 14.5, 15.3 · M 16.4, 15.7 · A 15.6, 16.7 · A+Z 18.0, 15.6 |

* Timed runs were serial, one thread, without the dense pass; their field digests equal the audited ones on both larger cases.
* Time differences are inside the run-to-run spread except M and A on the oval (about +9% and +10%). Two runs per arm cannot resolve more.
* Retained memory under M grows 6–15% at 2,000–3,000 unknowns, more than the 1.5% seen at 1,040. The record's small-system cost figure does not carry to larger systems.
* A third timing fixture (core 900, 1.13 GHz) was mislaunched by my script without its material setting; I excluded it.

## Limits of this review

* Forced compression, P1, sizes up to 3,040 unknowns, one Linux host. The automatic path picks dense LU at these sizes.
* I built S and M from the record's text, not from the cloud's temporary file; agreement on the three shared cases to the printed digit is the check that they match.
* I did not test P2, the record's petal or lossy controls, or anything on Windows.
* I offer no selection rule. I looked for one in the residuals and found none.

## Recommendation

Hold automatic selection, as the record says. If the work continues, the comparison worth paying for is M (or A+Z) applied unconditionally against I on larger systems, with rank, retained and peak memory and at least three timing pairs, plus a search for a request that defeats M. A trigger based on the retained residual should be dropped as a selector.

Evidence: branch `claude/stoic-johnson-3i6k4f`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0026-review/`.
