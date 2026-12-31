"""Rebuild GRIM's two libraries and check the actual DLL and SO on each CPU model."""

import csv
import os
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import numpy as np

root = Path(sys.argv[1]).resolve()
here = Path(__file__).resolve().parent
qemu = os.environ.get("QEMU") or shutil.which("qemu-x86_64")
wine = os.environ.get("WINELOADER") or shutil.which("wine64") or shutil.which("wine")
if not qemu or not wine:
    raise SystemExit("Need QEMU (qemu-x86_64) and WINELOADER (the 64-bit Wine loader).")
zig = [sys.executable, "-m", "ziglang", "cc"]
options = ["-O2", "-std=gnu99", str(here / "D3.c")]


def command(args, **kwargs):
    return subprocess.run(args, cwd=root, check=True, timeout=240, **kwargs)


command(["cc", "-march=x86-64", *options, "-lm", "-ldl", "-o", "probe"])
command(
    [
        *zig,
        "-target",
        "x86_64-windows-gnu",
        "-march=x86_64",
        *options,
        "-o",
        "probe.exe",
    ]
)
rows = []
values = root / "values.bin"


def read_values(n):
    with values.open("rb") as fp:
        m = np.fromfile(fp, "<c8", n * n).astype(complex)
        b = np.fromfile(fp, "<c8", 4 * n).astype(complex)
        w = np.fromfile(fp, "<c16", 4 * n)
        assert len(w) == 4 * n and not fp.read()
        return [m, b, w]


def compare(x, ref):
    assert np.isfinite(x).all() and np.linalg.norm(x) > 0
    err = np.max(np.abs(x - ref)) / np.max(np.abs(ref))
    assert err < 1e-5, err
    return float(err)


for label in ["first", "current"]:
    rev = (root / label / "REVISION").read_text().strip()
    native = root / label / "GRIM_Backend/po/calculation/native"
    source = sha256(
        b"".join(
            (native / f).read_bytes().replace(b"\r\n", b"\n")
            for f in ["full_wave.c", "even_mesh.c"]
        )
    ).hexdigest()
    names = ["full_wave.linux-x86_64.so", "full_wave.windows-amd64.dll"]
    original = {f: (native / f).read_bytes() for f in names}
    # Remove the two packaged files in this temporary archive to ensure a real build.
    for f in names:
        (native / f).unlink()
    command([sys.executable, str(native / "build.py")])
    for f in names:
        assert (native / f).read_bytes() == original[f], (rev, f)
        shutil.copyfile(native / f, root / f)
    for coated in range(1 if label == "first" else 2):
        baseline = None
        for win, library in enumerate(names):
            for cpu in ["host", "Nehalem", "SandyBridge"]:
                env = os.environ.copy()
                prefix = [] if cpu == "host" else [qemu, "-cpu", cpu]
                if win:
                    env.update(WINEDEBUG="-all", WINEDLLOVERRIDES="mscoree,mshtml=")
                    # Wine can relaunch itself outside qemu. Require CPUID in the EXE too.
                    env["WINELOADERNOEXEC"] = "1"
                    env.pop("WINELOADER", None)
                    runner = [wine, "probe.exe", library]
                else:
                    runner = ["./probe", "./" + library]
                values.unlink(missing_ok=True)
                args = prefix + runner + [str(coated), str(int(cpu == "Nehalem"))]
                out = command(
                    args, env=env, stdout=subprocess.PIPE, text=True
                ).stdout.strip()
                print(label, library, cpu, coated, out, flush=True)
                digest, avx, avx2, n, t, cols, volume, ma, mb, mw = out.split()
                assert (
                    digest == source
                    and (n, t) == ("34", "64")
                    and int(cols) == (24 if coated else 12)
                )
                if prefix:
                    assert (avx, avx2) == (str(int(cpu == "SandyBridge")), "0")
                arrays = read_values(int(cols))
                if baseline is None:
                    baseline = arrays
                errors = [compare(x, y) for x, y in zip(arrays, baseline)]
                rows.append(
                    {
                        "build": rev,
                        "library": library,
                        "sha256": sha256(original[library]).hexdigest(),
                        "rebuild_identical": True,
                        "sources": digest,
                        "runner": "Wine" if win else "Linux",
                        "cpu": cpu,
                        "AVX": avx,
                        "AVX2": avx2,
                        "coated": coated,
                        "nodes": n,
                        "triangles": t,
                        "volume_m3": volume,
                        "columns": cols,
                        "matrix_norm2": ma,
                        "rhs_norm2": mb,
                        "waves_norm2": mw,
                        "matrix_max_error_over_peak": errors[0],
                        "rhs_max_error_over_peak": errors[1],
                        "waves_max_error_over_peak": errors[2],
                    }
                )
assert len(rows) == 18
with (here / "data/D3.csv").open("w", newline="") as fp:
    writer = csv.DictWriter(fp, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
