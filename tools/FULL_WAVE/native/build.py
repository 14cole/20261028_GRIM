"""Build the checked-in portable libraries with Zig 0.13.0 on either host."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent/'fullwave/lib'
TARGETS = {'linux': ('x86_64-linux-gnu.2.28', 'wave.so'), 'windows': ('x86_64-windows-gnu', 'wave.dll')}
EXPORTS = ['fw_spectrum', 'fw_cells', 'fw_project', 'fw_clearance', 'fw_independent', 'fw_assemble', 'fw_waves',
           'fw_reduce', 'fw_grouped', 'fw_forward', 'fw_probe', 'fw_panels', 'fw_lanes',
           'fw_pack24','fw_unpack24','fw_orbits','fw_remainder','fw_mean_faces','fw_mean_charge']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(zig, system, destination):
    target, name = TARGETS[system]
    path = destination/name
    flags = ['cc', '-target', target, '-march=x86_64', '-std=c11', '-O3', '-ffp-contract=off',
             '-fno-math-errno', '-Wall', '-Wextra', '-Werror', '-shared', '-s']
    if system == 'linux':
        flags.append('-fPIC')
    sources = sorted(p.name for p in ROOT.glob('*.c'))
    subprocess.run([*zig, *flags, *sources, '-o', str(path), '-lm'], cwd=ROOT, check=True)
    if system == 'windows':
        image = bytearray(path.read_bytes())
        offset = int.from_bytes(image[60:64], 'little')
        if image[offset:offset+6] != b'PE\0\0\x64\x86':
            raise RuntimeError("Expected an x64 PE file")
        image[offset+8:offset+12] = bytes(4)
        path.write_bytes(image)
    if system == platform.system().lower():
        lib = ctypes.CDLL(str(path))
        for name in EXPORTS:
            getattr(lib, name)
        if system == 'windows':
            import _ctypes
            _ctypes.FreeLibrary(lib._handle)
    return path


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--zig', help='Zig executable. Defaults to PATH, then python -m ziglang')
    p.add_argument('--install', action='store_true', help='Replace packaged libraries and manifest')
    args = p.parse_args()
    compiler = args.zig or shutil.which('zig')
    zig = [compiler] if compiler else [sys.executable, '-m', 'ziglang']
    version = subprocess.check_output([*zig, 'version'], text=True).strip()
    if version != '0.13.0':
        raise SystemExit(f'Expected Zig 0.13.0, got {version}')
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        paths = [build(zig, system, Path(tmp)) for system in TARGETS]
        meta = {'zig': version, 'files': {f.name: digest(f) for f in
                [*sorted(ROOT.glob('*.c')), *sorted(ROOT.glob('*.h')), *paths]}}
        manifest = OUT/'manifest.json'
        if args.install:
            for f in paths:
                os.replace(f, OUT/f.name)
            manifest.write_text(json.dumps(meta, indent=2)+'\n', encoding='utf-8')
        else:
            if meta != json.loads(manifest.read_text(encoding='utf-8')):
                raise SystemExit("Build differs from manifest")
            for f in paths:
                if f.read_bytes() != (OUT/f.name).read_bytes():
                    raise SystemExit(f"{f.name} differs from checked-in library")
        print(json.dumps(meta, indent=2))


if __name__ == '__main__':
    main()
