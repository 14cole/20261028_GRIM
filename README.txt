Independent synthetic FREDDY review for cd3b67e969dae53e9406991e3aa6b44104c82991

Run in an isolated freddy_review directory. Put the contents of this branch
there and the pinned, history-free GRIM archive in src/. Move the FREDDY,
GHOST and backend tests, FREDDY README, FREDDY ibc/guide.py and GHOST Markdown
out of src/ before running. Install src/requirements.txt in a Python 3.11 venv.

mkdir -p home out
unset PYTHONPATH FREDDY_ROOT_PATH BUILD
export XDG_CONFIG_HOME="$PWD/home" XDG_CACHE_HOME="$PWD/home" MPLCONFIGDIR="$PWD/home/mpl"
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
. venv/bin/activate
for part in A B handoff angles C search edge D E sensitivity F cutoff G H limits
do
    python compare.py "$part" || break
done
python mutate.py

Run B before handoff and angles. Run G before H. Use a disposable out/
directory. mutate.py temporarily copies the FREDDY subtree under src/ and
changes one line per copy. Its controls reuse the comparison outputs, so
repeat the main loop afterwards if retaining CSVs. Qt diagnostics and
divide warnings from the singular stress case in limits are expected.

The initial orphan commit holds only references and expected cases.
make.py regenerates those in place from ref/. Run it only in a scratch copy.
cases/plan.txt records limits, inputs and the planned click path. Additional
source-directed probes are in compare.py. Reports use normalized fields
and complex absolute error. dB differences are signed model minus reference.
The 48 partial-wave comparisons use dimensionless radii and thicknesses
at 10 GHz. A cylinder's Ez or Hz is axial. Body results compare two exact
scattering boundary models, separate from full solver discretization error.

H drives real Qt widgets offscreen. It replaces only the unavailable help
widget, dialog file choices and message responses. It connects the integration
button to a standalone GHOST geometry tab with an empty saved-path fixture.
No user project or full application is required.

Open follow-up (part 2)

Use the same isolated environment and exports as above. In a new src/open
extract the complete snapshot of cd3b67e969dae53e9406991e3aa6b44104c82991,
including the tests and guide. Keep all changes outside that snapshot.

python -m zipfile -e grim.zip src/open
mkdir -p out/tmp
export BUILD=src/open TMPDIR="$PWD/out/tmp"
for part in radii exceedances confirm_radii fibers boxes witness dielectric acceptance diagonals pages switch drift additional verification docs corners wording timing
do
    python compare.py "$part" || break
done
python suite_mutations.py

radii writes tables for exceedances and confirm_radii. The committed
cases/radius_exceedances.csv is a copy of the resulting list of |error| > 3 dB
for the open cylinder sweep. Radius is in free-space wavelengths at 10 GHz.
The fixed sample index counts from 0.5 in steps of 0.025, random indices
follow seed 81236. Electric properties are relative. All μ = 1. Hz is axial.
The analytical surface impedance is checked against computed impedance
and 16 extra terms. No GHOST field solution is used as a reference.

fibers checks the binary recipe against an independent optical calculation
and records all seeds. timing compares the production search with display
construction disabled against just the best recipe from the prototype.
Run on an otherwise idle computer. The prototype uses the same production
metric and mixing functions and handles just this two-ingredient task.
It makes no claim of a certified optimum. boxes uses seed 217403 and
diagonals reuses the initial samples for its comparison. acceptance, pages,
verification and switch use offscreen Qt, synthetic files and scripted dialog
responses. switch delays a worker to reproduce a particular order of events.
Warnings for the singular stress cases in drift are expected.

suite_mutations.py accepts individual names, for example
python suite_mutations.py baseline pass
With no arguments it runs the baseline, each targeted group, and the full
suite for the list-status mutation. Inspect out/suite-* logs. Return codes
are those of the test child, so 0 means a green test group even with a fault.
A nonzero code can mean an assertion caught the fault. Original sources and
tests stay unchanged. The script edits only temporary copies in src/.
