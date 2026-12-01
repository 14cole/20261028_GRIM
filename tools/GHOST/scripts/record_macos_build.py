"""Record the native macOS build produced by the current runner."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import platform
import runpy
import subprocess


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    if platform.system() != "Darwin":
        parser.error("Run this recorder on the Mac that built the libraries.")
    root = Path(__file__).resolve().parents[1]
    arch = platform.machine()
    near = root / "ghost_backend/twod/assembly/native"
    bor = root / "ghost_backend/bor/native"
    symbols = runpy.run_path(str(near / "build.py"))["REQUIRED_SYMBOLS"]
    builds = [(near / f"libghost_{name}.darwin-{arch}.dylib", near / f"{name}.c", exports)
              for name, exports in symbols.items()]
    builds.append((bor / f"bor_stream_kernel.darwin-{arch}.dylib", bor / "bor_stream_kernel.c",
                   runpy.run_path(str(bor / "build_kernel.py"))["REQUIRED_SYMBOLS"]))
    libraries = []
    for path, source, exports in builds:
        if command("lipo", "-archs", str(path)) != arch:
            raise ValueError(f"Wrong architecture in {path}")
        deps = [line.strip().split(" (")[0] for line in command("otool", "-L", str(path)).splitlines()[1:]]
        if not deps or deps[0] != "@rpath/" + path.name or any(
                not dep.startswith(("/usr/lib/", "/System/Library/")) for dep in deps[1:]):
            raise ValueError(f"Unexpected install name or external runtime in {path}: {deps}")
        binary = ctypes.CDLL(str(path))
        for symbol in exports:
            getattr(binary, symbol)
        deployment = command("vtool", "-show-build", str(path)).split()
        min_os = deployment[deployment.index("minos") + 1]
        if tuple(map(int, min_os.split(".")))[:2] != (14, 0):
            raise ValueError(f"Expected deployment target 14.0, got {min_os}")
        libraries.append(dict(path=path.relative_to(root).as_posix(), bytes=path.stat().st_size,
                              sha256=sha256(path), architecture=arch, source=source.relative_to(root).as_posix(),
                              source_sha256=sha256(source), required_exports=list(exports),
                              needed_libraries=deps[1:], minimum_macos=min_os))
    info = dict(source_commit=args.commit, architecture=arch, macos=platform.mac_ver()[0],
                compiler=command("clang", "--version").splitlines()[0], sdk=command("xcrun", "--show-sdk-version"),
                bor_openmp=False)
    args.output.write_text(json.dumps(dict(builds=[info], libraries=libraries), indent=2) + "\n")


if __name__ == "__main__":
    main()
