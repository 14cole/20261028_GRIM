# UPD-270: fasteners under light coatings and with narrow gaps

GHOST session, four commits from `d421632f` to `9b547662`, corrections from my [review of UPD-264](../UPD-264/README.md). Reviewed on 2026-12-31.

**Result: right.** GHOST now solves fasteners under foam-like coatings and with narrow gaps, and the numbers are right. I checked the gaps against an exact solution that has nothing to do with GRIM: of 580 levels one is more than 3 dB off, in a null 64 dB below the peak. Most are within 0.5 dB.

## What changes

| Fastener, 10 GHz | UPD-264 | UPD-270 |
| --- | --- | --- |
| Metal half sphere under foam (eps 1.05) | refused; without the mesh check up to 8.5 dB off in weak looks | solved, within 0.5 dB |
| Slightly different plug in an absorber under foam | refused; 22 dB off | solved, within 1.3 dB |
| Ring gap 0.003 in wide, 0.03 in deep, empty | refused; up to 6 dB off | solved at 10, 5, 3 and 1 GHz |
| The same gap full of resin (eps 3) | refused | solved |
| Ring gap 0.012 in wide, 0.06 in deep, full of resin | refused | solved, at 5 GHz too |

- **Run fasteners with narrow gaps or under light coatings again** if you solved them with "Fixed, not checked". All others move by at most 0.1 dB, and one by 0.4 dB in a null.
- **When a material is too thin for the wavelength,** GHOST says so in plain words now.
- **A whole layer of air** drawn over the skin is solved now, within 0.5 dB in my test. UPD-264 refused it.
- **For line parts in Assembly** the guides say now: in the drawing without the gap, keep the two points where the gap's walls meet the skin.
- Whole round bodies and 2-D solutions stay the same; their code is not touched.

The causes stand on the [page of UPD-264](../UPD-264/README.md#light-coatings). The three parts of my correction are in, and one more: small panels on the skin's side of a gap too.

## Ring-shaped gaps against an exact solution

A flush metal head 0.4 in wide with a ring-shaped gap around it, in a flat metal skin. The session had listed filled gaps as "not checked against an exact or independent answer". So I wrote one, [`ring_gap.py`](ring_gap.py): the field in the gap's mouth is a sum of the exact modes of the ring, and above it all plane waves are added up, through a coating if there is one. It uses nothing from GRIM. Four, six and eight modes give the same levels, and a coating of thickness zero changes nothing.

Largest difference between the two in dB, VV / HH, at ten looks from straight on to 85 degrees ([`ring_gaps.py`](ring_gaps.py)). At 10 GHz VV nearly vanishes near 50 or 60 degrees; that one look stands by itself, "in the null":

| Ring gap, width x depth | Full of | 10 GHz | 5 GHz | 3 GHz |
| --- | --- | --- | --- | --- |
| 0.003 x 0.03 in | resin, eps 3 | 0.4 / 0.1, and 16 in the null | | |
| 0.003 x 0.125 in | nothing | 0.4 / 0.2, and 1.2 in the null | | |
| 0.003 x 0.125 in | resin | 0.7 / 0.2, and 0.1 in the null | | |
| 0.012 x 0.06 in | nothing | 0.4 / 0.1, and 0.4 in the null | | |
| 0.012 x 0.06 in | resin | 0.5 / 0.1, and 0.2 in the null | 0.2 / 0.2 | |
| 0.012 x 0.06 in | absorber, eps 8, mu 1.5 | 0.4 / 0.1, and 0.1 in the null | 0.4 / 0.2 | |
| 0.012 x 0.125 in | nothing | 0.6 / 0.1, and 0.1 in the null | | |
| 0.012 x 0.125 in | resin | 0.3 / 0.2, and 1.2 in the null | 0.4 / 0.2 | 0.5 / 0.5 |
| 0.012 x 0.25 in | resin | 0.6 / 0.3 | 0.4 / 0.3 | 0.4 / 0.4 |
| 0.02 x 0.1 in | eps 6 | 0.3 / 0.1, and 2.0 in the null | 0.3 / 0.2 | 0.4 / 0.6 |
| 0.05 x 0.1 in | nothing | 0.3 / 0.5, and 1.5 in the null | | 0.5 / 0.3 |
| 0.05 x 0.1 in | resin | 0.3 / 0.4, and 2.9 in the null | 0.3 / 0.2 | 0.5 / 0.7 |
| **Under a coating that goes on over it** | | | | |
| 0.012 x 0.06 in, 0.01 in of paint | nothing, resin | 0.5 / 0.1 both | | |
| 0.012 x 0.06 in, 0.07 in of foam | nothing | 0.5 / 0.3, and 0.8 in the null | | |
| 0.012 x 0.06 in, 0.04 in of absorber | nothing | 2.5 / 0.2, and 3.0 in the null | | |
| 0.012 x 0.06 in, 0.04 in of absorber | resin | 2.5 / 0.2, and 2.7 in the null | | |
| 0.012 x 0.125 in, 0.04 in of absorber | resin | 1.9 / 0.3 | | |

Under the absorber VV reads 1 to 2.5 dB too strong at 70 to 85 degrees, 12 to 37 dB below the peak. It is what the edges of GHOST's four plates leave over. With plates 1 wavelength wider all around, the first of these cases is within 0.9 dB up to 80 degrees and 1.8 dB at 85, the null included; a finer mesh or two more plates bring nothing. It is within 3 dB as it is, so nothing has to change.

## How deep may a filled gap be, to be drawn empty?

GHOST still refuses gaps full of a material at low frequencies, and its message and the guide say to draw them empty. For the two gaps that the guide names, 0.06 and 0.03 in deep, that is right. **For deeper ones it is not:** a gap about a quarter of a wavelength deep in its material resonates. Largest change of the level by the filling, looks to 80 degrees, within 30 dB of the peak, from the exact solution ([`empty_or_full.py`](empty_or_full.py)):

| Depth in wavelengths of the material | 0.03 | 0.05 | 0.075 | 0.1 | 0.125 | 0.15 |
| --- | --- | --- | --- | --- | --- | --- |
| 3 GHz, eps 3 | 0.2 dB | 0.2 dB | 0.3 dB | 0.5 dB | 0.7 dB | 0.8 dB |
| 3 GHz, eps 8 | 0.5 dB | 0.2 dB | 0.5 dB | 0.9 dB | 1.3 dB | 1.8 dB |
| 5 GHz, eps 3 | 0.4 dB | 0.2 dB | 0.4 dB | 0.7 dB | 1.0 dB | 1.4 dB |
| 5 GHz, eps 8 | 0.9 dB | 0.4 dB | 0.6 dB | 1.0 dB | 1.6 dB | 2.4 dB |

Gaps 0.003 and 0.012 in wide. **At 5 GHz and below it is within 1 dB up to a tenth of a wavelength deep.** For eps 3 that is 0.14 in at 5 GHz and 0.23 in at 3 GHz, for eps 8 0.08 and 0.14 in. A gap 0.25 in deep full of eps 5 returns up to 6 dB more or less than the empty one at 5 GHz. At 10 GHz filling matters more (3.4 dB straight on for resin 0.125 in deep), but there GHOST solves the filled gap.

The limit belongs in the message (`bor/fastener.py`, line 420) and in the guide (`NUMERICAL_METHODS.md`, "Draw it empty then."). Only text, so it comes with the next update.

## Also checked

| What | Result |
| --- | --- |
| All code, tests and guides of the four commits, read completely | nothing wrong found |
| The exact checks of UPD-264 again, on Windows: metal half spheres, coated half spheres, plugs in dense coatings, 14 arrangements of coatings on spheres | the same as before: VV / HH within 0.6 / 2.1, 1.3 / 0.6 and 0.6 / 0.5 dB, the spheres within 0.063 dB |
| Four plugs with 5% more eps under light coatings, and coatings that guide a wave | still refused |
| All tests on Windows: 113 files, 14 checks of the running window, 4,016 random actions. Without the fourth commit, which changes only the guide | passed, no error |
| All tests on Linux: 127 of 127 files and checks, 2,979 random actions | passed, no error |
| The fastener tests on Python 3.13 | passed |
| The example rivet on the Solver page | the same levels as before |

## What stays

- **Gaps full of a material at low frequencies are refused:** 0.012 x 0.06 in at 3 GHz, 0.003 x 0.03 in at 5 GHz. See above for when they may be drawn empty.
- **Very weak plugs under light coatings** (at most -77 dBsm) are refused. Without the mesh check their strong looks are right, their weak ones up to 21 dB off.
- **Coatings that guide a wave** along the skin are refused.
- Round fasteners in a flat skin only.

## Start

    python -W ignore ring_gap.py 0.012 0.06 "FILL=1;3-0.05j" GHZ=10,5 [COAT=0.04,8-0.5j,1.5-0.8j]
    python -W ignore ring_gaps.py CHECKOUT [ONLY=NUMBER,...] [GHZ=10] [check]
    python -W ignore empty_or_full.py [GHZ=3,5]

[`on_windows/`](on_windows/) holds the comparison for a Windows computer. The other checks are those of [UPD-264](../UPD-264/README.md).
