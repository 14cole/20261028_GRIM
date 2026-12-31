# UPD-264: fasteners in a flat skin, any arrangement of coatings, and two corrections of GHOST's round-body solver

GHOST session, seven commits from `9d512856` to `0d8c8204`, asked for by the owner. Reviewed on 2026-12-30.

**Result: right, with two weak spots: very light coatings such as foam, and very narrow gaps.** With the page's own mesh check, the usual setting, GHOST refused every wrong result there, and some right ones. With "Fixed, not checked" weak looks can come out 6 to 8.5 dB off. The causes are found, and one correction in three parts cures both, see [below](#light-coatings). **It is in `main` since [UPD-270](../UPD-270/README.md).**

## What is new

- **"Fastener in a flat skin"** on the Solver page for round bodies. One draws the half outline of a round fastener and ends it on the skin. GHOST works out what the fastener adds to an endless flat skin: it solves four round plates of different size, each with and without the fastener, and takes the plates' edges out. The saved file goes to the Assembly tab with a CSV of points, as it is.
- **More coatings on round bodies:** a second coating on a coating, separate coated areas, an air pocket under a coating. They were refused before.
- **Thin gaps need no mesh by hand,** and each side of a drawing is meshed for the materials next to it.
- **Two corrections of the solver:** the bare metal of a partly coated body used an equation that amplifies the mesh's error near a resonance of its hollow inside; and a fastener's own material changed the weights of the skin around it.
- **The Assembly guide** said that the edges of a test panel cancel in the difference with and without a part. They don't, and the guide says so now.

## Against exact answers

Largest error from straight on to 80 degrees off, 10 GHz without the page's mesh check, the last row with it. The answers: a metal or coated half sphere on metal by its image and the exact series, a plug of slightly different material in a coated skin to first order ([`fastener_exact.py`](fastener_exact.py)).

| Fastener | VV | HH |
| --- | --- | --- |
| Metal half spheres, radius 0.02, 0.1, 0.25 and 0.5 wavelengths | 0.5 dB | 0.3 dB |
| Metal half sphere, radius 1 wavelength | 0.6 dB | 2.1 dB, where HH is 35 dB below its peak |
| Five coated half spheres, one or two layers of eps 2.5 to 10 | 1.3 dB | 0.6 dB |
| Three plugs with 5% more eps or mu in a coated skin (eps 8 and 12) | 0.6 dB | 0.5 dB |
| Five of these cases again, at 3 and 17 GHz | 0.4 dB | 0.3 dB |

A sixth one at 3 GHz, a plug of -130 dBsm, was refused by the mesh check although it is within 1.2 dB. Codex found the same with metal domes and a third solver ([its third round](../../cross_review/results/codex_second_round/README.md)).

Coatings that guide a wave along the skin (eps 6, 2.6 and 3.2 mm at 10 GHz; eps 3.1, 6.8 mm) are refused with a message. That is right: the numbers would be 16 to 33 dB off.

## On a body, through the Assembly tab

What Assembly adds for one copy at a point, against GHOST's full solution of the whole body with and without the fastener, 10 GHz ([`on_a_body.py`](on_a_body.py)). Share of looks within 3 dB, and the typical difference. The total is always the body plus what is added.

| Body and fastener | VV, elevation 0 | HH, elevation 0 | VV, elevation 30 | HH, elevation 30 |
| --- | --- | --- | --- | --- |
| Flat end, 3 wavelengths radius, metal half sphere | 90%, 0.3 dB | 69%, 2.1 dB | 100%, 1.4 dB | 89%, 1.4 dB |
| Flat end, 3 wavelengths, rivet | 90%, 0.2 dB | 74%, 2.0 dB | 100%, 1.2 dB | 83%, 1.4 dB |
| Flat end, 5 wavelengths, rivet | 97%, 0.1 dB | 86%, 1.8 dB | 100%, 0.8 dB | 89%, 1.2 dB |
| Flat end, 2 wavelengths, coated rivet | 100%, 0.3 dB | 83%, 1.1 dB | 100%, 1.1 dB | 83%, 0.9 dB |
| Sphere, 2 wavelengths radius, metal half sphere | 82%, 0.4 dB | 77%, 1.3 dB | 89%, 0.9 dB | 77%, 1.7 dB |
| Sphere, 2 wavelengths, rivet | 60%, 2.7 dB | 100%, 2.5 dB | 66%, 2.7 dB | 100%, 2.5 dB |
| Sphere, 4 wavelengths, rivet | 77%, 1.4 dB | 100%, 1.4 dB | 83%, 1.5 dB | 94%, 1.4 dB |
| Sphere, 2 wavelengths, coated rivet | 77%, 0.6 dB | 83%, 0.2 dB | 71%, 0.9 dB | 77%, 0.5 dB |

What is outside:

- **On spheres,** looks within about 25 degrees of the skin's own horizon. VV is too weak there, by 4 to 8 dB at 15 to 25 degrees and 16 to 21 dB at 5 degrees above the horizon. HH of bare metal stays within 6 dB, HH of a coated skin falls like VV.
- **On flat ends,** looks within about 10 degrees of the end's own plane, up to 9 dB, up to 14 dB for the coated rivet. Elsewhere the wave from the end's round edge adds ripples of 2 to 3 dB, and up to 6 dB straight in front of the smallest metal end.
- **VH at elevation 30** is within 3 dB at 29 to 94% of the looks, with ripples of up to 7 dB on flat ends.

This is no fault of this update. Assembly takes the skin around every part as flat and endless, and a wave that runs over a body's edge or around its bend is not in the part's file.

## Coatings in any arrangement

Spheres whose coatings add up to one whole layer, against the exact series, at 3 to 12 GHz ([`regions_exact.py`](regions_exact.py)): 14 of 15 arrangements are solved, levels at most 0.063 dB off. `main` refused four of them. The fifteenth, an air pocket all around the metal, is refused as before; the same pocket drawn as a material with eps 1 is right to 0.005 dB. Partly coated bodies are a little less exact than before (a cap of air at 3 GHz 0.048 instead of 0.003 dB) and take 10 to 60% longer.

## Do old results change?

20 random bodies of each of nine kinds, before and after ([`same_as_before.py`](same_as_before.py)):

| Kind | Result |
| --- | --- |
| Metal, impedance surface, resistive bands, one complete coating, plain dielectric, card | the same numbers |
| Two coatings | at most 0.012 dB |
| Partly coated | at most 0.200 dB within 40 dB of the peak |
| Metal in a dielectric shell with air between | refused, as before |

## Light coatings

Two cases at 10 GHz without the mesh check, largest error up to 80 degrees off the normal:

- **A metal half sphere under foam:** radius 0.05 wavelengths, on metal, under a flat layer 0.06 wavelengths deep of eps 1.05. The bare half sphere is the answer to within a few tenths of a dB.
- **A plug in an absorber under foam:** radius 4 mm, 5% more eps than the 1 mm of absorber around it (eps 8 - 0.5j, mu 1.5 - 0.8j), under 1.8 mm of the same foam ([`foam_over_ram.py`](foam_over_ram.py)). It returns -88 dBsm straight on. The answer is that of the plug without the foam.

| | Half sphere, VV | Half sphere, HH | Plug, VV | Plug, HH |
| --- | --- | --- | --- | --- |
| UPD-264 | 2.5 dB | **8.5 dB**, in weak looks near 80 degrees | 4.6 dB, refused | 22.1 dB, refused |
| 1: the skin's impedance for a wave along the skin | 0.2 dB | 8.5 dB | | |
| 2: at least 20 panels per wavelength in air | 2.6 dB | 2.6 dB | | |
| 1 and 2 | 0.5 dB | 0.4 dB | 2.7 dB | 10.5 dB |
| 1, 2 and 3: the same panels in both plates, [`same_faces.diff`](same_faces.diff) | 0.5 dB | 0.6 dB | **1.3 dB** | **0.7 dB** |

**Cause 1.** To take the plates' edges out, GHOST needs the impedance that the skin shows to the wave from an edge. It takes the one for the look's angle. But that wave runs along the skin at every look, so the value for 90 degrees belongs there. For metal, RAM and paint the two hardly differ: the metal and coated half spheres and the plugs above move by at most 0.1 dB.

**Cause 2.** The skin that GHOST adds has 10 panels per wavelength in the coating. In a light one that is about 10 per wavelength in air, too few for the weak looks, and bare metal has the same 10. The correction takes at least 20 per wavelength in air, for each line of the skin by itself: with foam over an absorber only the foam's top needs them. A coating with an index of 2 or more keeps its 10.

**Cause 3.** What a small fastener adds is the difference of two plates, one with it and one without, and it can be a thousandth of what each of them returns. Around the fastener both have the same panels, so that their errors cancel. In its place they had not: the foam over the plug has the panels of the drawing, the bare skin there had others. With the same panels on every level face of the fastener that lies in the skin, the errors cancel there too. **Parts 1 and 2 alone are not enough:** with them the page's mesh check lets the 10.5 dB of the plug pass.

**With the page's mesh check, the usual setting, GHOST refuses every wrong result here:** the half sphere, the plug (its plates don't fit together), and four plugs with 5% more eps under light coatings (eps 1.05 to 3, 1.8 mm) that return at most -77 dBsm. "Fixed, not checked" lets the half sphere through. With the correction the page solves the half sphere, also under eps 1.3, and the plug under foam. The four plugs under light coatings stay refused. Their strong looks, VV from 60 to 85 degrees off the normal, are within 1 dB without the check, the looks 15 to 40 dB weaker up to 21 dB off.

The formula of cause 1 divides by zero for a layer of air exactly along the skin, which Codex found. The one in the patch has no such division and gives the same values as the present one, to 1e-12 on 3,000 random skins.

## Narrow gaps

Fasteners as one draws them, on bare metal, with the page's mesh check ([`small_fasteners.py`](small_fasteners.py)):

| Ring gap, width x depth | UPD-264, 10 GHz | with the correction, 10 GHz | with the correction, 5, 3 and 1 GHz |
| --- | --- | --- | --- |
| 0.012 x 0.06 in, empty | solved | solved | solved |
| 0.003 x 0.03 in, empty | refused | solved | solved |
| 0.012 x 0.06 in, full of resin, eps 3 | refused | solved | refused |
| 0.003 x 0.03 in, full of resin | refused | solved | refused |

**Is the refusal at 10 GHz right?** Partly. "Fixed, not checked" gives a number for each of them:

- The resin in the wide gap is within 0.7 dB of what finer meshes give. The page refuses a right result there.
- The narrow gaps are too weak a signal for that mesh. A gap full of a material with eps 1 must return the same as an empty one. In the gap 0.003 in wide the two differ by up to 5.8 dB in VV at 75 and 85 degrees, at -95 to -104 dBsm. With the correction they differ by at most 1.0 dB, in the wide gap by at most 0.4 dB.

**The cause is number 2 above,** here with bare metal. The finer comparison mesh moves VV of one plate by up to about 4.5% of the gap's peak at 55 to 75 degrees off the normal, and GHOST allows 2% on average over the looks. Finer corners or a finer rim of the plate don't help.

**At 5 GHz and below the refusal of a filled gap is right.** With eps 1 in the wide gap, "Fixed, not checked" is up to 1.8 dB off the empty gap at 3 GHz and 4.5 dB at 1 GHz, in the narrow one 3.0 dB at 3 GHz. It is the known weakness of GHOST's equations for materials at low frequencies. **Draw such a gap empty:** at 10 GHz the resin changes the level by 0.1 to 0.7 dB outside the deep minimum. That holds for these two gaps, not for much deeper ones, see [UPD-270](../UPD-270/README.md#how-deep-may-a-filled-gap-be-to-be-drawn-empty).

## The correction

[`same_faces.diff`](same_faces.diff) holds all three parts, one file, against `main` 53fb39ba. It is a trial; the final code is [UPD-270](../UPD-270/README.md). With the trial:

| Checked at 10 GHz | UPD-264 | with the correction |
| --- | --- | --- |
| Metal half spheres, radius 0.02 to 1 wavelength, VV / HH | 0.6 / 2.1 dB | the same |
| Five coated half spheres | 1.3 / 0.6 dB | the same |
| Three plugs in dense coatings, eps 8 and 12 | 0.6 / 0.5 dB | the same |
| Two plugs in thin coatings of eps 3 and 4 | 7.9 and 7.4 dB, refused | 8.2 and 2.9 dB, refused |
| Four skins that guide a wave | refused | refused |
| Four coated fasteners as one draws them: bond line, slit, gap under the coating, head a little thicker coated | solved | solved, levels at most 0.1 dB apart |
| Empty gaps, a dimple, a proud head on bare metal | solved, but for the narrow gap | solved |
| Tests for round bodies and for the page, on Windows and Linux | passed | passed |
| The plate without the fastener for 900 random drawings ([`bare_lines.py`](bare_lines.py)) | | complete, with every point of the fastener's level faces |

**All three parts are needed.** With 10 panels in air instead of 20 ([`same_faces_10.diff`](same_faces_10.diff), only for this comparison) the narrow gaps and the resin are refused again, at 1 GHz the wide empty gap too, and so is the half sphere under foam. The same number of panels where the fastener's face borders another material, a finer rim or a finer back brought nothing.

## Also checked

| What | Result |
| --- | --- |
| All code, tests and guides of the update, read completely (26 files) | the light coatings and narrow gaps above; nothing else wrong found |
| All tests on Windows and on Linux, with UPD-263 to 266: 113 files, 14 checks of the running window | passed |
| Random use of all tabs: 4,288 actions on Windows, 6,095 on Linux | no error |
| The new tests for round bodies on Python 3.13 | passed |
| The Solver page ([`in_window.py`](in_window.py)): the outline's choice, drawings that don't fit, a run, saving, the remembered entries | right |
| The way through the Assembly tab ([`in_assembly.py`](in_assembly.py)), six levels against the exact answer | within 0.01 dB |
| Ten fasteners as one draws them, with narrow gaps, dimples, bond lines and coatings ([`small_fasteners.py`](small_fasteners.py)) at 3 and 10 GHz | all solved without the mesh check. A dimple 0.002 in deep is within 0.4 dB of the answer to first order, a head that stands 0.001 in proud within 0.6 dB |
| The batch scripts with a fastener's drawing | refused with a clear message; whole bodies run as before |

## What stays

- **Round fasteners in a flat skin only.** On a curved skin the copy is right until the radar comes near the fastener's own horizon, see the table above.
- **A whole layer of air drawn as a material** (exactly eps 1, mu 1) over the skin is refused, with the trial too. In a gap it works. Since [UPD-270](../UPD-270/README.md) it is solved: a half sphere under it is within 0.5 dB of the bare one.
- **Gaps filled with resin** at 3 GHz and below, the narrow one at 5 GHz too. Draw them empty if they are [shallow enough](../UPD-270/README.md#how-deep-may-a-filled-gap-be-to-be-drawn-empty).
- A metal body in a radome with air between is refused in `main` too. Draw the air as a material with eps 1.

## Start

    python -W ignore fastener_exact.py CHECKOUT half|coated|weak|guided|air [GHZ=10] [check] [only=NUMBER,...]
    python -W ignore light_plates.py CHECKOUT [EPS=1.05]
    python -W ignore foam_over_ram.py CHECKOUT [EPS=1.05] [check]
    python -W ignore small_fasteners.py CHECKOUT [GHZ=3,10] [only=NAME;NAME] [single]
    python -W ignore on_a_body.py CHECKOUT flat|sphere RADIUS part=rivet|dome|coated
    python -W ignore regions_exact.py CHECKOUT
    python -W ignore same_as_before.py CHECKOUT ...

[`on_windows/`](on_windows/) holds the same runs for a Windows computer with several at once.
