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
