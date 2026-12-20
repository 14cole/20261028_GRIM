"""Check the host and all pinned inputs, writing a path-free provenance record."""

import datetime
import os
import platform
import re
import sys
import winreg
from importlib.metadata import version

import psutil

from config import (
    ROOT,
    RAW,
    PHASE4,
    FROZEN,
    SOURCE,
    PATCH,
    TREES,
    EVIDENCE,
    CONTROL,
    CANDIDATE,
    MAIN,
    PREV,
    LIB,
    read,
    sha,
    check,
    git,
    dump,
    fingerprint_inputs,
)
from runner import overlay
from tables import OUT, write


def registry(key, name):
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as h:
        return winreg.QueryValueEx(h, name)[0]


def verify_manifest(folder, name="SHA256SUMS"):
    rows = {}
    for line in (folder / name).read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        key, path = line.split(maxsplit=1)
        path = path.lstrip("*")
        assert path not in rows and (folder / path).resolve().is_relative_to(folder)
        assert key == sha(folder / path), path
        rows[path] = key
    return rows


def pins():
    assert sys.platform == "win32" and os.name == "nt" and sys.maxsize > 2**32
    for tree in [*TREES.values(), EVIDENCE]:
        check(tree)
    assert git(PHASE4, "rev-parse", "HEAD") == FROZEN
    assert not git(PHASE4, "status", "--porcelain", "--untracked-files=all")
    assert git(CONTROL, "rev-parse", SOURCE + "^{commit}") == SOURCE
    kit = RAW / "kit"
    outer = verify_manifest(kit)
    inner = verify_manifest(kit / "linux")
    assert len(outer) == 7 and len(inner) == 248
    assert (
        outer["01-qr-correction-recovery.patch"]
        == inner["01-qr-correction-recovery.patch"]
        == PATCH
    )
    prior = PHASE4 / "windows-qr-9031e3af"
    old = read(ROOT / "phase4-patch.json")
    assert old["patch_sha256"] == sha(prior / "support-9031e3af.patch")
    assert old == read(prior / "patch.json")
    patch = ROOT / "01-qr-correction-recovery.patch"
    assert git(CONTROL, "apply", "--check", str(patch)) == ""
    assert git(CANDIDATE, "apply", "--reverse", "--check", str(patch)) == ""
    files = read(ROOT / "source-manifest.json")["hashes"]
    verify = {}
    for path, pair in files.items():
        a, b = [
            sha(tree / path) if (tree / path).is_file() else None
            for tree in (CONTROL, CANDIDATE)
        ]
        assert [a, b] == pair
        verify[path] = dict(original=a, patched=b)
    assert len(verify) == 15
    a = read(RAW / "storage" / "build.json")
    assert sha(RAW / "storage" / "owned_storage.pyd") == a["binary_sha256"]
    return dict(
        base=MAIN,
        previous_evidence=FROZEN,
        inputs=PREV,
        review_commit=SOURCE,
        patch=PATCH,
        phase4_patch=old["patch_sha256"],
        outer=outer,
        inner_manifest_hash=sha(kit / "linux" / "SHA256SUMS"),
        outer_count=len(outer),
        inner_count=len(inner),
        files=verify,
        worker=fingerprint_inputs(),
        library=LIB,
        dense_allocator=a,
    )


def host():
    cpu = registry(
        r"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString"
    )
    oskey = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    u = registry(oskey, "UBR")
    n = read(RAW / "primary4-Rw" / "native.json")
    return dict(
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        platform=platform.platform(),
        windows_build=sys.getwindowsversion().build,
        update=u,
        edition=registry(oskey, "EditionID"),
        chip=cpu.strip(),
        physical=psutil.cpu_count(logical=False),
        logical=psutil.cpu_count(),
        affinity=psutil.Process().cpu_affinity(),
        ram=psutil.virtual_memory().total,
        available=psutil.virtual_memory().available,
        scratch_free=psutil.disk_usage(str(RAW)).free,
        power_overlay=overlay(),
        python=sys.version,
        packages={k: version(k) for k in ("numpy", "scipy", "psutil")},
        blas=[
            {
                k: r.get(k)
                for k in (
                    "internal_api",
                    "prefix",
                    "version",
                    "architecture",
                    "threading_layer",
                )
            }
            for r in n["blas"]
        ],
        native_build=n["sha256"],
        vendored_threadpoolctl=sha(
            CONTROL
            / "tools/GHOST/ghost_backend/execution/thread_control/_threadpoolctl.py"
        ),
    )


def tests():
    arrays = []
    summary = []
    for arm, count in zip(("B", "Q", "R"), (188, 193, 204)):
        path = RAW / f"tests-{arm}.txt"
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        line = re.search(r"Ran (\d+) tests in (\d+\.\d+)s", text)
        assert text.strip().endswith("OK") and int(line[1]) == count
        names = re.findall(r"(test_\w+) \(([^()\n]*)\) \.\.\. ", text)
        summary.append(
            dict(
                arm=arm,
                tests=count,
                elapsed=float(line[2]),
                exit="OK",
                raw_sha256=sha(path),
                named=len(names),
            )
        )
        arrays.extend(dict(arm=arm, method=k, qualification=v) for k, v in names)
    write("tests", arrays, zipped=True)
    return summary


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    provenance = pins()
    dest = OUT / "pins.json"
    if dest.exists():
        assert read(dest) == provenance
    else:
        dump(dest, provenance)
    dest = OUT / "host.json"
    value = host()
    if not dest.exists():
        dump(dest, value)
    if all((RAW / f"tests-{arm}.txt").is_file() for arm in TREES):
        dump(OUT / "unit.json", tests())
    print(value["platform"], value["chip"], value["packages"])
    print(
        "All four source pins, three solver trees, worker inputs and 255 kit entries verified."
    )
