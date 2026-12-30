"""Independently regenerate the six headless arrays and check the window files in order."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'R12'))
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
from bench import trial, np, fixtures


def verify():
    observed = json.loads((HERE / "observations.json").read_text())
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch)
        os.environ["REVIEW_TRIAL"] = str(folder)
        trial(folder, "stock", folder)
        independent = []
        for i, (mesh, coating) in enumerate(fixtures(folder)):
            field = np.load(folder / f"{i}.npy")
            digest = hashlib.sha256(field.tobytes()).hexdigest()
            name = f"{mesh.stem}_po_{coating.stem}.grim"
            independent.append([name, list(field.shape), digest])
    (HERE / 'headless.json').write_text(json.dumps(independent, indent=2) + '\n')
    assert len(independent) == 6 and independent == observed['results']
    print('All six filenames, array shapes and SHA-256 values agree.')


if __name__ == '__main__':
    verify()
