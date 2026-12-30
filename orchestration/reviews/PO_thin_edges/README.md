# Small roundings: an edge in a coarse mesh, none in a fine one

- **Version:** `main` `c01fce49`. Nothing in GRIM was changed for this page. The owner asked on 2026-12-29 whether a sharp front edge is more accurate, and whether that is like edge detection. **On the same day they said yes to building it in the PO Solver session:** a rounding much thinner than the wavelength counts as an edge, however finely it is meshed.
- **Exact answers:** from GHOST, which is part of GRIM: its 2-D solver for long fins and wings, its solver for round bodies for the round plate. Bare metal, PO without bounces.

## Thin fins and wings

The PO solver already looks for edges in the mesh. Where two neighboring triangles bend by more than 30°, it adds what an edge returns (from 10 to 30° only for a single bend). A rounding that is meshed in steps of 30° or less goes on turning, so it counts as curved skin and gets no edge return.

For a nose or a body that is right. For the front edge of a thin fin it is not: a rounding much thinner than the wavelength is an edge to the radar. So the same fin reads differently by how finely its front edge is meshed, and **the finer mesh gives the wrong answer**, in the field along the edge. That is HH for a level wing or fin, and VV for an upright one.

![One fin, meshed finely and coarsely around its front edge](thin_edge.png)

HH less exact, averaged from 0 to 30° from the plane of a long fin, 12 in deep, with a half-round front edge:

| Thickness | Frequency | Thickness in wavelengths | 3 to 5 steps around the edge | 6 steps or more |
| --- | --- | --- | --- | --- |
| 0.25 in | 1.5 GHz | 0.03 | -1.4 to +0.5 dB | **-15.3 dB** |
| 0.25 in | 3 GHz | 0.06 | -1.4 to +0.1 dB | **-9.7 dB** |
| 0.25 in | 6 GHz | 0.13 | -1.1 to -0.3 dB | **-5.4 dB** |
| 0.25 in | 10 GHz | 0.21 | -0.5 to -0.4 dB | -2.9 dB |
| 0.5 in | 1.5 GHz | 0.06 | -1.2 to +0.3 dB | **-10.0 dB** |
| 0.5 in | 3 GHz | 0.13 | -1.1 to -0.3 dB | **-5.4 dB** |
| 0.5 in | 6 GHz | 0.25 | -0.4 to -0.2 dB | -2.2 dB |
| 0.5 in | 10 GHz | 0.42 | +0.1 to +0.5 dB | -0.3 dB |
| 1 in | 1.5 GHz | 0.13 | -0.8 to 0.0 dB | **-4.9 dB** |
| 1 in | 3 GHz | 0.25 | -0.3 to -0.2 dB | -2.2 dB |
| 1 in | 6 GHz | 0.51 | +0.1 to +0.4 dB | 0.0 dB |
| 1 in | 10 GHz | 0.85 | -0.4 to -0.2 dB | 0.0 dB |

With 3 to 5 steps, every look from 0 to 60° is within 3 dB in all twelve cases. A front edge cut square is as good up to a quarter of a wavelength of thickness.

- **In 3-D it is the same.** A round plate, 12 in across and 0.25 in thick, whose rim is seen at every slant. HH within 3 dB of exact, meshed finely → coarsely: 25 → 67% of looks at 1.5 GHz, 2 → 74% at 3 GHz, 15 → 100% at 6 GHz, 49 → 100% at 10 GHz.
- **One swept fin** (front edge 10 in long, 0.25 in thick) seen square to its front edge, 52° from the nose: exact (from the 2-D solution, for an edge this long) -15.9 dBsm at 1.5 GHz and -15.2 at 3 GHz. Fine mesh -30.2 and -24.5, coarse mesh -16.8 and -16.8.
- **Airfoils** follow the same rule: 16 in deep and 6% thick, HH at 1.5 GHz is within 2.4 dB with 8 to 40 points on each side, and 6.2 dB too low with 60.

## Small fillets: the rear rim and corners

The same rule misses a small fillet between two surfaces, and there it costs more. The rear rim of a tube returns most of what PO sees from the nose. With a fillet of 1/16 to 1/4 in, meshed in six steps, that return is gone. The 96 in rocket body, 8 in wide, PO alone, averages less exact in dB:

| Frequency, fillet | | 0 to 3° off the nose, HH / VV | 3 to 10° | 10 to 30° |
| --- | --- | --- | --- | --- |
| 1.5 GHz, 1/8 in | Fillet meshed, as today | **-30.3 / -29.6** | **-27.4 / -32.7** | **-11.1 / -15.7** |
| | Rim counted as one 90° edge | -2.4 / -1.7 | -1.4 / -6.4 | -1.6 / -4.1 |
| 3 GHz, 1/8 in | Fillet meshed, as today | **-29.2 / -28.4** | **-19.9 / -27.4** | **-6.2 / -13.0** |
| | Rim counted as one 90° edge | -1.9 / -1.0 | +0.9 / -5.8 | -0.4 / -0.2 |

What is left with the edge counted is what PO alone is off with a sharp rim as well. With "Solve the round body with GHOST" checked, this body is right already: every look is within 0.1 dB, as GHOST solves it with its fillet. So it concerns PO alone, and bodies that are not round.

On a long square bar, 6 in, with fillets of 1/16 to 1/2 in, HH from 15 to 45° off the normal is 2.5 to 6 dB too low on average for radii up to an eighth of a wavelength, and 52 to 74% of looks are within 3 dB. With one edge for each corner it is within 0.6 dB, and all looks are within 3 dB.

## Trials for a rule

[joined_edges.py](joined_edges.py) keeps the finely meshed skin and adds the returns of K edges that share the bend of the rounding:

- **One edge for each 90° of the rounding** fits all three shapes: one for a fillet, two for the half-round front edge of a fin. HH on fins is within 0.8 dB on average up to a radius of an eighth of a wavelength, and all looks are within 3 dB.
- **The rear rim sets the limit.** One edge is right up to a radius of 0.06 wavelength. At 0.13 wavelength it is 5 dB too high near the nose, and two or three edges with a smaller bend each are right. So the bend of about a tenth to an eighth of a wavelength of skin may be joined in one edge.
- **There is no jump at larger roundings.** On bars with radii from 0.25 to 0.85 wavelength, three edges for each corner are within 0.5 dB of exact on average. From about half a wavelength on, the skin without edges is as good. A body's own curvature must stay out: counting every bend of the rocket body puts HH from 30 to 80° off the nose 3 dB lower at 1.5 GHz, where it is too low already.
- **Counting each small bend as an edge of its own does not work.** It is right for fins and bars, but the rear rim stays 13 to 29 dB too low near the nose at 1.5 GHz, as only its first bends are seen from the front.

## What it does not mend

**The field across the fin** (VV for a level fin) is too high near the plane of the fin. For the fin in the picture, from 0 to 10° it is 15 dB too high on average, and finding the edge makes that 21 dB: 57 → 36% of its looks are within 3 dB. For the round plate it helps a little up to 6 GHz. No shape of the front edge that was tried puts it right.

In a trial with the edge's return for the field along it only (not in GRIM), HH on the round plate is as good as with all of it, and VV stays about as it is today. That is for thin fins only: the rear rim and corners need the return in both.

**A whole vehicle was not compared with an exact answer.** On a 96 in rocket with four such fins, finding the edges moves single looks by up to 17 dB in HH and 25 dB in VV, most of all from 30 to 60° from the nose. That shows how much is at stake, not that the whole rocket gets closer.

## Two more ideas, measured on 2026-12-29: little to gain

The PO Solver session asked the owner about two additions to the rule of UPD-212. Both were tried on long fins, 12 in deep, bare metal, against GHOST's exact 2-D solution, seen from the front.

**One edge instead of two at a thin rear that is cut square** ([square_rear.py](square_rear.py), 0.125 to 0.5 in thick, 1.5 to 10 GHz, 0 to 30° from the plane of the fin):

- HH is right already: averages within 0.5 dB, every look within 3 dB.
- VV: up to 0.064 wavelengths of thickness, looks within 3 dB go from 16 to 29% up to 26 to 58%, and the average rises by about 2 dB. In the plane of the fin VV stays 12 to 35 dB too high. From 0.1 wavelength on, hardly anything changes.

**The crease of a shallow bevel, 10 to 27°, as an edge in every mesh** ([crease.py](crease.py), 0.25 to 1 in thick, 1.5 to 10 GHz, 0 to 90°):

- HH with and without the crease: every look within 3 dB. The average from 0 to 30° moves by up to 1.4 dB.
- VV from 0 to 30°: 46% of looks within 3 dB with the crease, 55% without it. The average moves by up to 1.7 dB.

So neither brings fins within 3 dB. What is off is VV near the plane of the fin, where a wave runs along the skin. Physical optics doesn't have that wave.

## A third idea, measured on 2026-12-29: VV near the plane of thin wings

Nothing of this is in GRIM. PO takes the lit skin as if the wing were thick, and leaves the other skin dark. But a wave that runs along a thin wing with its field across it hardly notices the wing at first, so both skins carry nearly the same current. PO misses that, and near the plane of the wing its rear edge returns far too much in VV.

**The field of a half plane along both skins** (Sommerfeld's exact solution) describes it. The current at each place is that of the incident wave times 2F(±√(k·d)), with + on the lit skin and - on the other. d says how much longer the way around the front edge and along the skin is than the direct way. F is 1/2 at the front edge and goes to 1 and 0 far behind it, which gives PO's 2 and 0 again. The rear edge's return is multiplied by g², where g is the difference between the two skins there. HH stays as it is.

[Long straight wings](../../cross_review/results/fourth_round/scripts/po/thin_wave.py), bare metal, against GHOST's exact 2-D solution: airfoils 4 to 12% thick and 12 to 30 in deep, fins 12 in deep with square and sharp rears, plates 6 to 20 in deep with square and rounded sides, at 1.5, 3 and 6 GHz. Share of looks within 3 dB in VV, and how far off on average:

| Thickness in wavelengths | Cases | 0 to 10 degrees off the plane, edge rule | half plane | 10 to 60 degrees, edge rule | half plane |
| --- | --- | --- | --- | --- | --- |
| below 0.05 | 8 | 5%, 13.4 dB | 89%, 1.3 dB | 47%, 3.5 dB | 100%, 0.7 dB |
| 0.05 to 0.1 | 19 | 11%, 12.3 | 94%, 1.2 | 51%, 3.6 | 97%, 1.3 |
| 0.1 to 0.2 | 22 | 2%, 8.7 | 97%, 0.9 | 58%, 3.7 | 68%, 2.4 |
| 0.2 to 0.5 | 20 | 32%, 6.1 | 98%, 0.8 | 67%, 2.8 | 79%, 2.1 |
| above 0.5 | 6 | 68%, 2.7 | 93%, 0.8 | 91%, 1.3 | 88%, 1.5 |

[Round plates in 3-D](../../cross_review/results/fourth_round/scripts/po/thin_disk.py) with a rounded rim, 12 to 32 in wide, 1/4 and 1/2 in thick, against GHOST's round-body solver, share of looks within 3 dB in VV:

| | 0 to 10 degrees: `main`, edge rule, half plane | 10 to 60 degrees |
| --- | --- | --- |
| 1.5 GHz, 4 plates, 0.03 to 0.06 wavelengths thick | 30%, 3%, 100% | 25%, 46%, 92% |
| 3 GHz, 3 plates, 0.06 to 0.13 wavelengths | 13%, 7%, 10% | 35%, 68%, 70% |

At 3 GHz the trial is still 4 to 6 dB too high near the plane of these plates, where the exact level is mostly below -37 dBsm.

**Tried on whole rockets on 2026-12-30, and not to be built.** The PO Solver session put it on the fins of [nine finned rockets](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8212513841), 16 cases at 1.5 and 3 GHz and elevations of 0 to 30 degrees, with the fins given by hand, which is the best case. The reference is a full-wave solver of its own that is not part of GRIM. Looks within 3 dB go from 47 to 48% in VV and from 42 to 44% in HH, and with "Solve the round body with GHOST" from 49 to 50% and from 46 to 48%. On three fins alone it helps in their plane (12 to 67% in VV), but no longer from 10 degrees above it (22 to 29%, at 20 degrees 23 to 21%). Short fins are off with the field in their plane as well, and the trial leaves that as it is. I agree with the session: it isn't worth building.

**What stayed open here before that:** swept wings, fins on a body, how to find the thin parts and the front edge for each look in a mesh, and the time it takes. A simpler form, a [factor on the rear edge alone](../../cross_review/results/fourth_round/scripts/po/grazing.py), takes only 5 to 8 dB off the false return of thin wings and brings hardly any look within 3 dB.

## What to do until then

- **Fins and wings:** mesh the rounding of a thin fin or wing in 3 to 5 steps from one side to the other, or cut it square. Tested up to 1 in of thickness and 10 GHz.
- **Rims and corners with a small fillet:** draw them sharp in the PO mesh.
- Before the change goes into `main`, a whole rocket with fins is to be compared with a full-wave solution.

## To run it again

- [thin_edges.py](thin_edges.py) `CHECKOUT facets|airfoils|plate|fin`, or `CHECKOUT curves CURVES.npz` for the picture, which [edge_plot.py](edge_plot.py) `CURVES.npz OUT.png` draws. Each part takes less than a minute.
- [joined_edges.py](joined_edges.py) `CHECKOUT rim GHZ`, `CHECKOUT bar` or `CHECKOUT fin`: fillets, and the trials for a rule.
- [rocket_fins.py](rocket_fins.py) `CHECKOUT GHZ`: the whole rocket.
- [strip_ends.py](strip_ends.py) `CHECKOUT`: a strip 300 mm deep and 2 mm thick with round ends, 1 to 10 GHz, results in [Codex's PO review](../../cross_review/results/po_codex/README.md#p9-a-thin-strip-with-round-ends). A case for the trial.
