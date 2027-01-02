# Solutions for judging PO at 6 and 10 GHz

For the [check of PO at 6 to 10 GHz](../../cross_review/po_at_6_to_10_ghz.md): whole vehicles with all their waves, at the frequencies at which a desktop PC has nothing but PO so far.

**Who made them:** the orchestrator session, with [`mirrored.py`](../accuracy_goal/mirrored.py). It takes the equations and the triangles of GRIM's **Full wave** and solves a symmetric vehicle in parts, one for each half or quarter between its mirror planes. The script isn't part of GRIM.

**State, 2027-01-02, 17:30 UTC:** `codex_6.npz` is new, with finer triangles (112,100 instead of 53,684 unknowns) and the corrections that **Full Wave** is about to get ([why](../full_wave_long_bodies/README.md)). Without them 35 of its 1,448 looks were more than 3 dB off or on the wrong side of -40 dBsm, 20 of these within 30 degrees of azimuth from the nose. The others in bare metal at 6 GHz are being made again in the same way, and the two at 10 GHz follow today. The coated ones stay: on a long round body the corrections change next to nothing with this coating.

**What is in a file:** `F` (724, 2), complex, in meters, VV and HH as the PO Solver tab names them; level in dBsm = 20·log10|F| + 10.99. The looks stand in the order elevation 0, 10, 20, 30 degrees, each with 181 azimuths from the nose (0) to the tail (180) in steps of 1. `N` is the number of unknowns.

| Vehicle ([drawings](../accuracy_goal/drawings)) | 6 GHz, bare | 6 GHz, coated all over | 10 GHz, bare |
|---|---|---|---|
| Finned rocket, `cad_codex` | [`codex_6.npz`](codex_6.npz) | [`codex_6_coated.npz`](codex_6_coated.npz) | being made |
| Four canards, `cad_canards` | [`canards_6.npz`](canards_6.npz) | [`canards_6_coated.npz`](canards_6_coated.npz) | being made |
| Straight wings and a tail, `cad_cruise` | [`cruise_6.npz`](cruise_6.npz) | – | – |
| Mid wings and tail fins, `cad_cruciform` | [`cruciform_6.npz`](cruciform_6.npz) | – | – |
| Seven fins (one tail fin missing) | [`pec_6.npz`](../codex_full_wave/one_mirror) | – | – |

The coating is GRIM's example `magnetic_100mil.csv`, 220.4+262.1j ohm at 6 GHz. A dash: too large for the machine that I have here (16 GB).

**How far to trust them:** those that are not new yet use the settings of GRIM's **Full Wave** as it is today (sides of 0.22 wavelengths, finer along sharp edges). At 1.5 and 3 GHz 99.5 to 99.9% of the looks above -40 dBsm were within 3 dB of much finer solutions with these settings ([UPD-278](../UPD-278/README.md), [UPD-279](../UPD-279/README.md)). At 6 GHz Codex's own solver agrees with the one of the seven fins in 98.1% of the looks, and in every look of -20 dBsm or more ([page](../codex_full_wave/README.md)).

**Flat sides:** the drawings have 48 flat sides around, and so have the solutions at 6 GHz. That matters only for weak looks there: the finned rocket drawn with 96 sides gives 98.9% of its 1,412 looks at -40 dBsm or more within 3 dB of `codex_6.npz`, and 92.1% within 1 dB. All the others lie below -30 dBsm, and above -20 dBsm the two are never more than 0.7 dB apart. So PO from a mesh with 60 or 72 edges around can be judged by them, but for a single look below -35 dBsm a difference of 3 dB may come from the drawing (19% of those looks). The solutions at 10 GHz are made from drawings with 96 sides.
