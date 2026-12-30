#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p evidence
python -B - <<'PY'
import json
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    result = subprocess.run([sys.executable, "-B", "acceptance.py", "--write", tmp])
    old = json.loads(Path("../R2/evidence/observations.json").read_text())["status"]
    expected = dict(old, **{"Frequency.test_joint":"PASS", "Metal.test_mixed":"PASS"})
    text = (Path(tmp)/"observations.json").read_text()
    if result.returncode != 1 or json.loads(text)["status"] != expected:
        raise RuntimeError("The strict acceptance result changed. Check each R2 status.")
    print("Replay verified. Both frequency tests now pass. Six unrelated failures remain.")
    Path("evidence/acceptance.json").write_text(text)
PY
python -B experiments.py
python -B timing.py
python -B score.py
