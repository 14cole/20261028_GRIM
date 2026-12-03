"""Run both independent binary trees in fresh interpreters and cross-score their complex fields."""
import json, os
from pathlib import Path
import subprocess, sys
import numpy as np


def main():
    baseline, candidate, output = [Path(arg).resolve() for arg in sys.argv[1:]]
    output.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parent
    for version, product in (("baseline", baseline), ("candidate", candidate)):
        for kind in ("control", "fault"):
            env = dict(os.environ, OPENBLAS_NUM_THREADS="1", QT_QPA_PLATFORM="offscreen",
                       MKL_NUM_THREADS="1", OMP_NUM_THREADS="1",
                       PYTHONPATH=os.pathsep.join(map(str, (root, product/"tools/GHOST"))))
            subprocess.run([sys.executable, str(root/"check.py"), str(output/f"{version}-{kind}"), version, kind],
                           env=env, check=True, cwd=product)
    reference = output/"baseline-control"/"fields.npz"
    errors = {}
    with np.load(reference) as ref:
        for file in sorted(output.glob("*/fields.npz")):
            with np.load(file) as fields:
                assert fields.files == ref.files == ["VV", "HH"]
                errors[file.parent.name] = {key:float(np.max(abs(fields[key]-ref[key]))/np.max(abs(ref[key]))) for key in ref}
                assert max(errors[file.parent.name].values()) <= 1e-12
    (output/"errors.json").write_text(json.dumps(errors, indent=2))
    print(json.dumps(errors))


if __name__ == "__main__":
    main()
