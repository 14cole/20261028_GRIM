#!/bin/bash
# From repo root, with first-review objects available locally.
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH="$PWD:$PWD/tools/GHOST" QT_QPA_PLATFORM=offscreen
D=review/plotting_codex_2/t7
previous=c61244df973b7eaaaad9ec76b3f57e873ada78d6
# Run the first review scripts against the CURRENT checkout.
.venv/bin/python - "$previous" "$D" <<'PY'
import sys, tempfile, subprocess
from pathlib import Path
previous,out = sys.argv[1:]
with tempfile.TemporaryDirectory() as tmp:
    scripts = Path(tmp)/'review'/'plotting_codex'
    scripts.mkdir(parents=True)
    for name in ['setup_grid','reference','waterfall_trial','imaging','sampling','cuts','levels','window','waterfall_time']:
        file = name+'.py'
        (scripts/file).write_bytes(subprocess.check_output(['git','show',previous+':review/plotting_codex/'+file]))
    for test in ['imaging','sampling','cuts','levels','window','waterfall_time']:
        with open(Path(out)/(test+'.txt'),'w') as log:
            subprocess.run([sys.executable,str(scripts/(test+'.py'))],stdout=log,check=True)
PY
.venv/bin/python "$D/probe.py" > "$D/probe.txt"
