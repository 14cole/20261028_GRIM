# UPD-038: GHOST 2-D files get the range direction of all other data

Commit `a983783b` of `claude/great-wozniak-0th2pz`, on top of `main` 0ad6f8c3. The owner agreed to the change on 2026-12-24. It answers the first of the older points in
[the review of UPD-009 to 012](../UPD-009_to_012/README.md#already-on-main-for-a-later-update).

**What changes for the user:** in Azimuth vs. Downrange, GHOST 2-D files now have the same side for near and far as every other file, as ISAR and as the Time Gate. Older pictures of these files look mirrored compared with new ones. Whoever used
Flip Y to correct them has to turn it off; the documentation says so.

## Checks

**A cylinder solved by GHOST itself** (`../UPD-009_to_012/cylinder_four_sides.py`): a thin metal cylinder at X = 0.20 m, Y = 0.35 m, saved as a file and seen from 0, 90, 180 and 270 degrees. On `main` the plot has all eight positions (four sides,
VV and HH) on the wrong side of the origin. With the update all eight are right within 2 mm, and the Time Gate has the cylinder at the same place.

**The same point in three kinds of file** (`../UPD-009_to_012/range_direction.py`): -23.71 in for GHOST 2-D, for Assembly or SENTRi and for undeclared data. ISAR and the Time Gate agree.

**What could still use the old direction:** nothing found. The frame name `ghost_native_slant` was read nowhere. This plot cannot be recorded as a script, so no saved script changes. Slides keep the picture that was copied.

**All tests on the merged version** (tree `9bb3ffe8`):

| | Linux | Windows |
|---|---|---|
| Test files | 50 of 50 | 50 of 50 |
| Area checks | 13 of 14 | 14 of 14 |
| Recorded results against `main` | 2,329 identical, none changed | |
| Random use | 1,939 actions, no error | 11,067 actions, no error |

The one exception on Linux is the known loss of references to None in PySide6 with Python 3.11, which is not part of the suite. Three tests are new. They fail on `main` and pass with the update.

**Merged** as `6a799a2c` on 2026-12-24.

**Not checked:** real measurement files, a real Windows PC.
