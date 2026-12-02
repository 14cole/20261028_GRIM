COMPLETED FREQUENCY RESULTS

Open or drag completed/*.grim into the GRIM results viewer. Each file
contains one completed frequency and all solved polarization channels.
Bistatic results have a separate file for each incidence angle.

To run the geometry again, open inputs/geometry.geo in the solver.
Keep the material CSV files alongside it. Geometry units: meters.

To recover/export a combined sweep, use Solver > Tools > Recover
Completed Run and select run.json. Missing frequencies are not filled.
The frequencies/*.npz files are internal recovery records; renaming
them to .grim does not convert them.

After a verified complete final export, this entire run folder is
removed once its solver result is released. Copy any individual
frequency .grim files elsewhere if you want to keep those too.
