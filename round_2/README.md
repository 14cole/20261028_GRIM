# PPT round 2

The reports on issue 81 are reproduced here for convenience. Run from a fresh directory containing the sparse source tree as grim, this branch as review and the supplied requirements installed in venv. The scripts use synthetic inputs and disposable files. Keep outputs, cache files and logs private. They can contain local paths. No real Windows Office automation was run. Invoke paths shown as round_2/... with the review/ prefix.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export MPLCONFIGDIR="$PWD/mpl" XDG_CACHE_HOME="$PWD/cache"
venv/bin/python review/round_2/replay.py
venv/bin/python review/round_2/replay.py --variant seam edges gaps freq refused transfer office imprint hertz matching selections late checks pictures reference companions
export PYTHONPATH="$PWD/grim"
for program in sweeps labels warnings_probe plots/background
do
  venv/bin/python review/round_2/$program.py
done
venv/bin/python review/round_2/office/imprint2.py grim
```

Use A.md for interpretation of old FAIL lines and the close cases. Run each revision in a fresh directory. Do not keep PYTHONPATH pointing at one checkout while checking another. Source under grim must be unmodified. The review scripts do not need history. Version under review is 86a884201a89e25cbbef3b55376a9099884b41f6. Comparison is a3a89518d3c79275488bc00805383ca669cab78a.

## Part B

Use the offscreen environment above for the GUI scripts. Run each separately. Figure values and pixels are compared to explicit synthetic inputs. The Office probes use stand-ins. Read the scope in B.md before interpreting counts.

```sh
for f in plots/three plots/boundary plots/edges2 plots/short plots/polar plots/recover close/actions close/load close/paging
do
  venv/bin/python review/round_2/$f.py
done
venv/bin/python review/round_2/close/paging.py collision
for f in nth nth_imprint residue
do
  venv/bin/python review/round_2/office/$f.py grim
done
```

### B5 only

Use a new, disposable parent with a separate **full** checkout called lab on 86a88420. Use the same venv through an absolute path. Remove any source checkout from PYTHONPATH first. The commands below assume the new parent is beside review, grim and venv. Do not reuse the mutants directory with a different source, generator or Python version. Seed 81302 and Python 3.12.14 identify the campaign's AST traversal and selection. The runner stores private logs and changes under mutants. Keep them out of version control.

```sh
unset PYTHONPATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
../venv/bin/python -B ../review/round_2/mutate.py --baseline
JOBS=4 ../venv/bin/python -B ../review/round_2/mutate.py
../venv/bin/python -B ../review/round_2/score.py
../venv/bin/python -B ../review/round_2/witness.py 5 13 15 26 46 66 86 119 135 147 152 159 173 175 190 197 199 208
```

This takes hours. Four workers used a 16 GiB machine. Reduce JOBS for smaller systems. Use Linux with prlimit installed. Mutant 115 requests an extremely tall bitmap and the runner now caps that child's address space. The ledger records test counts separately from the exit code. An exception or incomplete suite is distinct from a complete pass. The witness script prints both successful and failing controls.

## Part C

The color perception screen uses colorspacious 1.1.2 in addition to the original requirements. Keep extra packages outside the source checkouts. From the original parent with the offscreen settings above, run the following.

```sh
venv/bin/pip install --target support colorspacious==1.1.2 --no-deps
export PYTHONPATH="$PWD/grim:$PWD/support"
venv/bin/python review/round_2/identity.py
venv/bin/python review/round_2/practice.py
venv/bin/python review/round_2/readability.py
venv/bin/python review/round_2/office/offset.py grim
```

The [Microsoft member matrix](office/contracts.md) separates documented behavior from the effects that still need Windows testing. The statistics and viewing references are in [C.md](C.md).

## Part D

See [D.md](D.md) for the five decisions. Use new output directories and keep all output outside both checkouts. Install the portable writer separately. The extraction trial creates and removes its own temporary copy and checks the pinned SHA.

```sh
venv/bin/pip install --target writer-support python-pptx==1.0.2
export PYTHONPATH="$PWD/writer-support"
venv/bin/python review/round_2/portable/portable.py grim new-output
venv/bin/python review/round_2/portable/portable.py grim inherited-output --inherit-notes
mkdir mock-output
(cd mock-output && ../venv/bin/python ../review/round_2/briefing/mock.py)
unset PYTHONPATH
venv/bin/python review/round_2/choices/tradeoffs.py
venv/bin/python review/round_2/extract/extract.py grim
```
