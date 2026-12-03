"""Prepare disposable copies of the public experiment and the three exact patch combinations."""
from pathlib import Path
import hashlib
import json
import platform
import shutil
import subprocess
import sys
from zipfile import ZipFile

import psutil

BASE = "36cbcfe7c8429722e7329578eae655de9ba6d451"
CLAUDE = "b179bce88e5c62dcc87416a71153e74e3cdb9ccb"


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *map(str, args)]).decode().strip()


def prepare(product, study, exports):
    assert git(product, "rev-parse", "HEAD") == BASE
    assert git(study, "rev-parse", "HEAD") == CLAUDE
    sources = study / "archived"
    results = study / "results"
    results.rename(sources)
    results.mkdir()
    for name in ("ring.geo", "spiral.geo", "thin1500.geo"):
        shutil.copyfile(sources / name, results / name)
    assert hashlib.sha256((results / "ring.geo").read_bytes()).hexdigest() == (
        "856010849afe0ce11619515bc2706a57fc2c6e86bd9bfc8bf47a7cb13066b7cf")
    exports.mkdir()
    archive = exports / "product.zip"
    git(product, "archive", "--format=zip", "--output=" + str(archive), BASE, "tools/GHOST")
    patch_sets = {"m36": (), "m36_trim": ("trim",), "m36_decline": ("decline",),
                  "m36_both": ("trim", "decline")}
    patches = {"trim": "trim-before-admission.patch", "decline": "decline-before-assembly.patch"}
    with ZipFile(archive) as package:
        for name, keys in patch_sets.items():
            root = exports / name
            package.extractall(root)
            for key in keys:
                git(root, "-c", "core.whitespace=cr-at-eol", "apply", study / patches[key])
    detail = dict(base=BASE, study=CLAUDE, python=platform.python_version(), platform=platform.platform(),
                  physical=psutil.cpu_count(logical=False), logical=psutil.cpu_count(),
                  ram_gib=psutil.virtual_memory().total / 2**30, patch_sha256={
                      key: hashlib.sha256((study / path).read_bytes()).hexdigest() for key, path in patches.items()})
    print("HOST", json.dumps(detail), flush=True)
    (exports / "host.json").write_text(json.dumps(detail))
    sys.path.insert(0, str(exports / "m36/tools/GHOST"))
    from ghost_backend.twod.assembly.native import far, near, table, library_path
    assert near.available() and far.tile_library() and table.library()
    for name in ("near", "far", "table"):
        path = Path(library_path(name))
        print("NATIVE", path.name, hashlib.sha256(path.read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    prepare(*[Path(x).resolve() for x in sys.argv[1:]])
