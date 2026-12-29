# Third skeptical review: today's corrections

The [second round](second_round.md) and the Codex reviews led to 13 updates in one day (UPD-190 to 202, 132 files, about 6,200 added lines). Apart from their authors and the orchestrator nobody has looked at them. A correction made in a hurry is a good place for a new fault.

- **before:** `c01fce4956cd1e054f7c2d7628c564fad48a9765`
- **after:** `1fbbfe8a31417438158aed33c1ef6ceed8ac7b02` (`main` on 2026-12-29, 09:12 UTC)

The rules of the earlier rounds hold: assume that something is wrong, calculate for yourself, compare with something that doesn't come from GRIM, try to refute each finding before you report it, and change nothing in GRIM. Read the orchestrator's reviews only afterward.

What counts most, in this order:

1. A number that was right before and is wrong now, without a word to the user.
2. A number that is still wrong after the correction, in a case close to the one that was corrected.
3. Something that worked before and is refused, lost or slow now.
4. Data of the user that can be lost.

## Areas

| Area | Updates | What to look at |
| --- | --- | --- |
| Plotting, ISAR, Python | 191, 194, 202 | Steps, gaps and the shown area of ISAR images; Mask Cut levels in even, mixed, uneven and repeated sweeps; files with moved phase centers; PIO export; recorded scripts |
| PPT | 192, 197, 199 | Everything that decides which frequencies and azimuths of several files belong together, line breaks, polar plots, statistics, saved deck figures, export over existing files |
| FREDDY | 190, 196, 200 | Added frequency rows, lossless and thick stacks, S-parameters into material values, recipes for mixtures, outdated results, saved projects |
| Assembly and GHOST | 193, 195, 198, 201 | Lines seen edge-on, Save as and point files, thin dielectric strips, CEM Tools, outdated results |

## Known, not a fault

- What the briefs of the earlier rounds list under "Known, not a fault", what the guides name as a limit, and what the board lists under "What the owner decided".
- ISAR: pedestals of up to −21 dB beside a target when a sweep has some finer steps; with uneven steps as well, a Mask Cut can be up to 3 dB off. One direction missing in every pass of a sweep that has several passes splits the image in two.
- Material Mix: with three or more ingredients another seed can find a better recipe.
- PPT: elevations stored in 32 bits above about 32 degrees may not match those of another file.
- PO Solver: small roundings in fine meshes, looks into round pipes, a nose that is a separate solid, and shadows of large meshes are being corrected.
- GHOST: round bodies of foam-like material are being corrected.
