# Assembly: the findings, repeated

The numbers are right but for the three points below. The reviewer compared them with sums of their own and with exact solutions: copies on every kind of face, with angles, rolls, units and mirrors (within 2e-4), lines on flat and curved skins, moved and turned files, shadows (lines within 6e-4, copies within 1.4e-3), and 910 numbers of the Results page.

**1. A line on a flat top or bottom is missing from the cut at elevation 0. Confirmed, the one that matters most.**
Repeated the way a user does it: GHOST's 2-D results of a slab with and without a groove (10 x 14 mm, 4 GHz), subtracted in CEM Tools, placed as a line of 0.6 m on the flat top of a box. VV, seen square to the line, in dBsm:

| Elevation | 0° | 0.1° | 0.25° | 1° |
|---|---|---|---|---|
| GRIM | none | −9.5 | −9.4 | −9.0 |
| Exact 2-D solution | −9.5 | −9.5 | −9.4 | −9.0 |

The flat bottom does the same with the signs reversed. The line's own file holds the value at 0°, and GRIM never reads it. If the top is tilted by 0.0001°, the line returns from one side and not from the other. Results shows "none" for the line, and no message tells why.
A ring line on a straight tube is missing in the same way when it is seen exactly from the end: nothing, where GHOST's exact round-body solution has −20 dBsm.
Older than the updates of this round. For 3-D parts the owner had this corrected on December 27 (UPD-124); lines were not part of that.

**2. A copy exactly at the tip of a pointed nose points sideways. Confirmed.**
With only x, y and z in the CSV, the copy takes the direction of one of the triangles that meet at the tip: 72° off the axis on a cone of 18° half angle, 68° on an ogive, however fine the mesh is. No message. With the right direction in the CSV the build stops, because it differs too much from that triangle. **Maximum normal mismatch** under Advanced lets it through.

**3. "Show the change from the body alone" leaves out half of a compared result that counts azimuth differently. Confirmed; the reviewer had it as a suspicion.**
A result from −180 to 180° beside a vehicle built from 0 to 357°: 60 of 120 azimuths are drawn.

Scripts: `assembly_flat_line.py` (1; writes its files into the folder named in `FILES`), `assembly_groove_exact.py`, `assembly_line_kinds.py` and `assembly_ring_on_tube.py` (1), `assembly_tip.py` and `assembly_tip_levels.py` (2), `assembly_compared_turn.py CHECKOUT OUT` (3, with the same `FILES`), `assembly_full_disk.py CHECKOUT OUT` (what the tab says when the disk is full; `TINY` names a folder on a very small drive).
