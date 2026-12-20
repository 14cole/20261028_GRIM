"""Prepare a new isolated Windows lab from an existing local Git object store. No network or push."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
KIT = "benchmarks/ghost-2d-qr-review-34a31872"
PHASE4 = "benchmarks/ghost-2d-windows-qr-phase4"
BASE = "9031e3af37857db4cd78c330b57722d0f03885a4"
OLD = "8124e8c999a16dcb70fcfab50e171e84a5d6abce"
SOURCE = "97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12"
INPUTS = "62c42d35bae5956856ecae67f4eb566c18cd4758"
PATCH = "adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c"
OLDPATCH = "cad0915fae5e2c64e47d3956f7b854ab5f154d2ae42d805d9bb441fa8dccf27e"


def git(tree, *args):
    return subprocess.check_output(
        ["git", "-C", str(tree), "-c", "core.autocrlf=false", *args]
    )


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_plain(tree):
    assert git(tree, "rev-parse", "HEAD").decode().strip() == BASE
    assert not git(tree, "status", "--porcelain")
    for path, checks in json.loads((ROOT / "source-manifest.json").read_text())[
        "hashes"
    ].items():
        p = tree / path
        assert (sha(p) if p.is_file() else None) == checks[0]


def materialize(repo, kit):
    kit.mkdir(exist_ok=False, parents=True)
    manifest = git(repo, "show", f"{SOURCE}:{KIT}/SHA256SUMS")
    (kit / "SHA256SUMS").write_bytes(manifest)
    for line in manifest.decode().splitlines():
        digest, k = line.split(maxsplit=1)
        assert Path(k).name == k and k not in (".", "..")
        data = git(repo, "show", f"{SOURCE}:{KIT}/{k}")
        assert hashlib.sha256(data).hexdigest() == digest
        (kit / k).write_bytes(data)
    linux = kit / "linux"
    linux.mkdir()
    with zipfile.ZipFile(kit / "GHOST-2D-QR-review-34a31872.zip") as z:
        for f in z.infolist():
            p = (linux / f.filename).resolve()
            assert p.is_relative_to(linux.resolve()) and f.file_size < 100 * 2**20
            if f.is_dir():
                continue
            p.parent.mkdir(exist_ok=True, parents=True)
            assert not p.exists()
            p.write_bytes(z.read(f))
    for line in (linux / "SHA256SUMS").read_text().splitlines():
        h, name = line.split(maxsplit=1)
        assert (linux / name).resolve().is_relative_to(linux) and sha(linux / name) == h
    assert sha(kit / "01-qr-correction-recovery.patch") == PATCH
    assert sha(ROOT / "01-qr-correction-recovery.patch") == PATCH


def config(lab):
    return {
        k: str(v)
        for k, v in dict(
            RF_BASE=lab / "B",
            RF_OLD=lab / "Q",
            RF_CANDIDATE=lab / "R",
            RF_PHASE4=lab / "prior" / PHASE4,
            RF_INPUTS=lab / "inputs",
            RF_RAW=lab / "raw",
            PHASE2_CONTROL=lab / "B",
            PHASE2_EXPERIMENT=lab / "R",
            PHASE2_OUT=lab / "raw",
            PYTHONUTF8="1",
            PYTHONDONTWRITEBYTECODE="1",
            OMP_NUM_THREADS=1,
            MKL_NUM_THREADS=1,
            OPENBLAS_NUM_THREADS=1,
        ).items()
    }


def prepare(repo, lab):
    assert sys.platform == "win32" and sys.maxsize > 2**32 and __debug__
    assert (
        not lab.exists()
        and not lab.is_relative_to(repo)
        and not lab.is_relative_to(ROOT)
    )
    for sha1 in (BASE, OLD, INPUTS, SOURCE):
        git(repo, "cat-file", "-e", sha1 + "^{commit}")
    lab.mkdir(parents=True)
    raw = lab / "raw"
    materialize(repo, raw / "kit")
    study = lab / "review"
    study.mkdir()
    for k in ("scripts", "plans"):
        shutil.copytree(
            ROOT / k,
            study / k,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".ruff_cache"),
        )
    for k in (
        "inputs.json",
        "requests.json",
        "n5.geo",
        "source-manifest.json",
        "phase4-patch.json",
        "01-qr-correction-recovery.patch",
        "requirements.txt",
    ):
        shutil.copyfile(ROOT / k, study / k)
    (study / "results").mkdir()
    for name, revision in [
        ("inputs", INPUTS),
        ("prior", OLD),
        ("B", BASE),
        ("Q", BASE),
        ("R", BASE),
    ]:
        git(repo, "worktree", "add", "--detach", str(lab / name), revision)
    for name in "BQR":
        check_plain(lab / name)
    for tree, path, digest in [
        (
            lab / "Q",
            lab / "prior" / PHASE4 / "windows-qr-9031e3af" / "support-9031e3af.patch",
            OLDPATCH,
        ),
        (lab / "R", study / "01-qr-correction-recovery.patch", PATCH),
    ]:
        assert sha(path) == digest
        git(tree, "apply", "--check", str(path))
        git(tree, "apply", str(path))
        git(tree, "apply", "--reverse", "--check", str(path))
    env = config(lab)
    text = "\n".join(
        "$env:" + k + " = '" + v.replace("'", "''") + "'" for k, v in env.items()
    )
    (lab / "environment.ps1").write_text(text + "\n", encoding="utf-8-sig")
    for k in list(os.environ):
        if k.startswith("GHOST_"):
            os.environ.pop(k)
    os.environ.update(env)
    sys.path.insert(0, str(study / "scripts"))
    import config as settings

    for tree in [*settings.TREES.values(), settings.EVIDENCE]:
        settings.check(tree)
    subprocess.check_call([sys.executable, "-B", str(study / "scripts" / "cases.py")])
    print("Created verified detached worktrees and a separate empty results folder.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("repository", type=Path)
    ap.add_argument("new_lab", type=Path)
    opts = ap.parse_args()
    prepare(opts.repository.resolve(), opts.new_lab.resolve())
