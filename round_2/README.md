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
