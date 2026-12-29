# UPD-212, PO Solver: a rounding much smaller than the wavelength is an edge, however finely it is meshed

Commit d2af2cfddf199c9e3411aa602d893f4def57526d, one commit on `main` 7f17623d, reviewed on top of UPD-206 to 211 (tree 79fbb6563e78cd67e8dec9dc0c446072b3678da0). [The finding](../PO_thin_edges/README.md); the user approved the build.

GRIM found an edge only where two triangles bend by more than 30 degrees. A round fin front or a small fillet in 6 or more steps was missed. Now every bend of a rounding with a radius of up to 0.3 wavelengths gets its share of one edge that joins the skin on both sides, and that fades out up to 0.5 wavelengths.

| Check | before | with UPD-212 |
| --- | --- | --- |
| [Long fins](../PO_thin_edges/thin_edges.py) 0.25, 0.5 and 1 in thick, round front in 3 to 24 facets, 1.5 to 10 GHz, HH, less GHOST's 2-D solver | 3 to 15 dB too low from 6 facets on where the radius is below 0.11 wavelengths | within 0.7 dB, 100% of looks within 3 dB |
| The same, VV | -1.6 to +4.1 dB on average (submission) | -0.4 to +5.9 dB on average, 36 to 100% within 3 dB: no gain, as the submission says |
| [Whole fins and swept wings](../PO_thin_edges/shapes.py), 3, 6 and 12 steps against 24, at 1.5, 3 and 6 GHz | up to 11.5 dB apart | within 0.3 dB, uneven triangles too |
| [Blocks with rounded edges](rounded_block.py) (4 x 1.5 x 0.6 in with 1/16 in, 12 x 8 x 2 in with 1/8 in) in 2 to 12 steps, against sharp blocks, 1.5 to 10 GHz (new) | HH 17 to 100% of looks within 3 dB, VV 35 to 100% | HH 93 to 100%, VV 93 to 100%; only the small block at 1.5 GHz has 71 to 79% in VV |
| [Fillet on the rear rim](../PO_thin_edges/joined_edges.py), 1/16 to 1/4 in, 0 to 3 degrees off the nose, PO alone, less GHOST | about 30 dB too low | 0 to 3 dB too low |
| [Coated fins](coated_fin.py), 100 ohm, 50+100j ohm and 377 ohm, HH, less GHOST's 2-D solver (new) | 100 ohm 4 to 19 dB too low, depending on the mesh | 100 ohm 4 to 5.5 dB too low in every mesh; 50+100j ohm 2 to 4 dB; 377 ohm 11 to 18 dB. A fin cut square reads the same in `main` |
| [Level over frequency](jump.py), 0.4 to 20 GHz in steps of 0.5% | | no jump |
| [Each frequency alone against a run, five positions in space](../PO_thin_edges/rule_checks.py) | | the same; within 0.04 dB |
| Box, cylinders, ogive, ball, thick fin | | the same, at most 0.03% of the strongest return |

**Limits that stay**
- VV of thin fins is not better, and coated edges are still 4 to 5 dB (100 ohm) too low in HH, more for an absorber. Both are limits of the edges in PO, not of this rule.
- A run with very many frequencies needs more memory at its start: 47,880 triangles with 501 frequencies 0.86 GB instead of 0.24, 191,520 triangles with 1,001 frequencies 3.7 GB instead of 0.3 ([script](many_frequencies.py)). The session gets this as a small fix of its own.

**Result:** right.
