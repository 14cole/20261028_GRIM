# PO Solver, the edge rule (UPD-212): what the fourth review found

Checked: commit `d2af2cfd` on `main` `2291f6ef`. "Before" is `main` without the rule. The rule does what it was built for: thin fins in HH, small fillets and duct lips. Two things have to change before it goes into `main`, and the first one shows an older fault as well. The scripts are in [`scripts/po/`](scripts/po/): start them there with `PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python SCRIPT CHECKOUT`.

## 1. A low step, rib or gap with rounded corners reads as a full edge

A bare metal rocket 8 in wide and 48 in long, with a small step or gap all around 30 in behind the tip, PO without bounces against GHOST's exact solution for round bodies (`low_steps.py`). Mean error in dB and share of looks within 3 dB, 0 to 10 degrees from the nose:

| 1.5 GHz, 0.062 in = 0.008 wavelengths | before | with UPD-212 | with the trial below |
| --- | --- | --- | --- |
| Step, outer corner rounded, foot sharp | HH +0.8, 83%; VV −0.6, 83% | **HH +4.6, 17%; VV +4.0, 33%** | HH +0.8, 83%; VV −0.6, 83% |
| Gap, lips rounded, bottom sharp | HH −1.1, 100%; VV −1.1, 83% | **HH −6.7, 33%; VV −11.6, 0%** | HH −1.1, 100%; VV −1.1, 83% |
| Step, all corners sharp | **HH +4.6, 17%; VV +4.0, 33%** | the same | HH +0.8, 83%; VV −0.6, 83% |
| Gap, all corners sharp | **HH −5.1, 33%; VV −4.2, 50%** | the same | HH −1.1, 100%; VV −1.1, 83% |
| All corners rounded | right as in the last column | right | right |

- With all bounces it is the same (`f1_bounces.py`): +5.9 dB straight at the nose.
- Long shapes against GHOST's exact 2-D solution, HH, share within 3 dB before and with UPD-212 (`f1_ribs.py`, `fix_step.py`): a rib 0.08 in thick and 1/8 in high 100 → 78% at 1.5 GHz and 100 → 53% at 3 GHz, a doubler 1/8 in thick 100 → 69% at 1.5 GHz.
- **Drawn with sharp corners, the same step or gap is off in `main` today.** That is how a lap joint is usually drawn. Without its edges it is nearer to the exact solution up to a height of 0.06 wavelengths (1.5, 3 and 6 GHz, steps, gaps and steps back); at 0.13 wavelengths both are alike. So the 0.1 wavelengths on either side, within which bends are joined, fit here too.
- Cause: the way along the skin ends at a sharp inward bend (`Roundings.ends`, `_ways`), so the 90 degrees of the foot are never set against the 90 degrees of the corner.

## 2. In a finer mesh the creases at the ends of a rounding count twice

A half-round front drawn in 4 to 6 flat steps ends in two creases of 18 to 30 degrees. If each step is two or more triangles wide, these creases still count as edges of their own beside the joined one (`f2_fans.py`: fin 8 x 16 x 0.25 in, 5 steps, every triangle split into four, the skin the same to the last digit): up to 9.5 dB in VV and 2.7 dB in HH at 1.5 GHz, 6.8 and 2.0 at 3 GHz, 3.8 and 0.4 at 6 GHz, at looks within 20 dB of the peak. `main` gives 0.00 dB. On the uneven swept fin of `shapes.py` in 6 steps up to 6.5 dB, seen from the rear.

- Cause: a crease learns only from the triangles beside it and their direct neighbors that it belongs to a rounding (`joined`, the loop over `_FEW`).
- One row of triangles per step is not affected, whatever its size.

## A trial that mends both

[`edge_trial.diff`](scripts/po/edge_trial.diff), 33 lines in `small_roundings.py`:

- The way of `_join` and `_between_walls` goes on over sharp inward bends, whose turn then counts.
- A sharp bend that is joined no longer counts by itself, also if nothing is left of the edge.
- `_left`: a drawn edge (over 70 degrees) loses what the skin bends back within 0.1 wavelengths on both sides. A low step, rib or gap has no edge then, whichever way it is drawn.
- `_reached`: a crease belongs to the rounding if the way along the skin meets a counted bend within 0.1 wavelengths.

Result: `f2_fans.py` 0.0 dB in all cases; steps and gaps as in the last column above; thin fins as good as with UPD-212 (`thin_edges.py facets`: HH −0.8 to +0.5 dB and 100% within 3 dB in 3 to 24 steps, but for radii over 0.4 wavelengths). It is a trial, not a finished change.

## 3. Small, open

VV of a rounded block with 8 steps still moves with refining (39% of the looks at 3 GHz by more than 0.5 dB, 4% by more than 3 dB; `s1.py`), and by up to 1.0 dB when the body is moved or turned (`i1.py`), HH by up to 0.6 dB. The cells fixed in space (`_cells`, `_merged`) are the likely reason for the second.

## Checked and right

Rounded corners of 12 to 60 degrees; NACA sections with a cut rear (HH 100% within 3 dB in all 24 cases, before down to 68%); half-round bumps; duct lips at 1.5 GHz (HH 75 → 100%); slender round bodies of irregular triangles (at most 0.1 dB); 21 odd meshes; scaling, order of frequencies, one frequency alone; no jumps over the radius. Not better but known: VV of small fins. Struts about a quarter wavelength deep get worse in VV (an ellipse 2 x 0.5 in at 1.5 GHz: 100 → 46%).
