# Regrouping as a recovery when Compressed stalls: plan, written before opening Codex's results

Read so far: the request, `order_only.py` (21 lines), `pec8000_at15.geo`, and a diff showing the attached `tol.py` is my own
harness unchanged. Not opened: `README.md`, any `.json`, `.jsonl` or `.npz` in the attachment.
Baseline main `5d39208`. Host: one Linux container (glibc), 4 logical CPUs, about 15 GiB RAM. No Windows.
Research only; nothing in the product tree changes.

The rule under test, used unchanged on every fixture: coordinates are rotated by 30 degrees only inside `spatial_order`
(the function that orders unknowns into clusters). Geometry, angles, tolerances and gates are stock.

## Fixtures (fixed P1 meshes, 180 monostatic angles, both polarizations)

| Role | Fixture |
|---|---|
| Original failure | conductor pentagon, 15,999 unknowns, 500 GHz (`pec16000.geo` from my study) |
| Original failure, smaller | conductor pentagon, 8,000 unknowns, 250 GHz (electrically the same as Codex's 15 GHz case) |
| My own large concave conductor | chevron (arrowhead, one reentrant corner), 10,000 panels at 10 panels per wavelength |
| My own large elongated conductor | 20:1 closed strip, 8,000 panels at 10 panels per wavelength |
| Coated body, if the hierarchical path accepts it | conductor pentagon with a thin lossy coat, about 4,000 panels per interface |
| Stock already solves | conductor pentagon 8,000 unknowns at 62.5 GHz; lossy dielectric pentagon, 12,000 unknowns, 94 GHz |
| Should refuse | chosen by Dense alone, before any regrouped run: the first of (nested two-material pentagon on a fixed mesh at 12 GHz; then the same at 11 / 13 / 14 GHz; then a conductor pair with a 1e-4 wavelength gap) whose same-mesh Dense result fails the condition gate (estimate above 1e6) |

I do not know in advance which of my own fixtures stall under stock. Each is reported as whatever it turns out to be.

## What is recorded for every run

Outcome (published / refused and the message), quality gate, condition estimate, residual maximum, error against same-mesh
Dense per polarization (max over angles of |F - F_ref| / max|F_ref|), operator bytes, wall time.

## Criteria, fixed now

- **Recovers**: on a fixture where stock stalls, the regrouped run publishes, passes the gate, and each polarization is within
  1e-9 of Dense. Condition estimate within a factor of 2 of Dense's.
- **Safe**: on the should-refuse case the regrouped run must not publish with a passing gate. If it does, I stop and report
  that first.
- **Harmless**: on cases stock already solves, the regrouped run also publishes within 1e-9 of Dense. A regrouped failure
  here does not rule out a retry (the retry only runs after a failure) but shows the grouping is not better in general.
- **Not luck** (side check, does not change the rule): on the original failures only, also try 15, 45, 60 and 90 degrees.
  If 30 works and most others do not, I will say the success looks fragile.

## Cost, fresh processes, wall time and peak process-tree RSS (sampled every 50 ms by a wrapper)

On the 15,999-unknown failure and on any of my own that stall:
1. failed stock attempt, then regrouped retry (two processes: times added, peak is the larger);
2. Automatic as shipped (failed hierarchical attempt, then Dense, one process);
3. Dense from the outset.
Then at a RAM grant below Dense's forecast (about 8.4 GiB for the 15,999 case; I will use 6 GiB): confirm Dense is refused,
and whether the regrouped retry publishes.

## Decision rule

- **Adopt one retry**: recovers every stalled fixture, safe, and path 1 beats path 2 on time or peak RAM.
- **Restrict to when Dense cannot fit**: recovers and is safe, but path 2 is cheaper when Dense fits.
- **Close**: unsafe, or it fails to recover a stalled fixture and the 30-degree success looks like luck.
One stalled fixture it cannot recover is enough to say it is not a reliable recovery, whatever else I recommend.
