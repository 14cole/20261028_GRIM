"""Build and load-check the optional 2-D C99 kernels before replacing them."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import uuid


REQUIRED_SYMBOLS = {
    'table': ('ghost_table_eval',),
    'far': ('ghost_far_block', 'ghost_far_flux_p1', 'ghost_scatter_columns', 'ghost_scatter_tile',
            'ghost_scatter_has_fused'),
    'near': ('ghost_near_box_arguments', 'ghost_near_box_blocks', 'ghost_thin_analytic',
             'ghost_thin_squares', 'ghost_thin_remainder', 'ghost_thin_contract',
             'ghost_near_has_fused', 'ghost_p1_touching', 'ghost_p1_separated',
             'ghost_p1_interval', 'ghost_poly_shared', 'ghost_wave_recur', 'ghost_wave_moments'),
}
_LOAD_CHECK = (
    'import ctypes, sys\n'
    "if sys.platform == 'win32': ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002 | 0x8000)\n"
    'lib = ctypes.CDLL(sys.argv[1])\n'
    'missing = [name for name in sys.argv[2:] if not hasattr(lib, name)]\n'
    'if missing:\n'
    "    sys.stderr.write('missing exports: ' + ', '.join(missing) + '\\n')\n"
    '    sys.exit(3)\n'
)


def _find_compiler(requested=None):
    if requested:
        return shutil.which(requested) or (
            str(Path(requested).resolve()) if Path(requested).is_file() else None)
    for name in ('cc', 'gcc', 'clang'):
        resolved = shutil.which(name)
        if resolved:
            return resolved
    if platform.system().lower() == 'windows':
        for path in ('C:/msys64/ucrt64/bin/gcc.exe', 'C:/msys64/mingw64/bin/gcc.exe'):
            if Path(path).is_file():
                return path
    return None


def _subprocess_options():
    if os.name != 'nt':
        return {}
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    return {'startupinfo': startup}


def validate_library(path, symbols):
    """A fresh worker must load every export without a compiler-specific PATH.

    Loading in this process would retain a Windows mapping of the staged DLL
    and prevent its atomic rename. The isolated child also avoids NumPy and
    any loaded numerical libraries masking a missing runtime dependency.
    """
    try:
        checked = subprocess.run(
            [sys.executable, '-I', '-c', _LOAD_CHECK, str(Path(path).resolve()), *symbols],
            check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            timeout=30, **_subprocess_options())
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f'Native library load check timed out for {Path(path).name}. '
                           'The previous library was not replaced.') from exc
    if checked.returncode:
        detail = checked.stderr.strip() or checked.stdout.strip() or '(no output)'
        raise RuntimeError(f'Native library load check failed for {Path(path).name} '
                           f'(exit code {checked.returncode}):\n{detail}\n'
                           'The previous library was not replaced.')


def build(output_dir=None, compiler=None):
    root = Path(__file__).resolve().parent
    return [build_one(root, name, output_dir=output_dir, compiler=compiler)
            for name in REQUIRED_SYMBOLS]


def build_one(root, name, *, output_dir=None, compiler=None):
    if name not in REQUIRED_SYMBOLS:
        raise ValueError(f'Unknown native kernel: {name}')
    system = platform.system().lower()
    if system not in ('windows', 'linux'):
        raise RuntimeError('Native 2-D builds support Windows and Linux.')
    resolved = _find_compiler(compiler or os.environ.get('CC'))
    if resolved is None:
        raise RuntimeError('No C compiler is available; the Python evaluator remains usable.')
    root = Path(root).resolve()
    destination = Path(output_dir).resolve() if output_dir is not None else root
    destination.mkdir(parents=True, exist_ok=True)
    if system == 'windows':
        filename = f'ghost_{name}.dll'
    else:
        filename = f'libghost_{name}.so'
    output = destination / filename
    temporary = output.with_name(f'.{output.stem}.{uuid.uuid4().hex}.tmp{output.suffix}')
    # No fast-math or contraction: preserve double-precision interpolation.
    flags = ['-O3', '-std=c99', '-ffp-contract=off', '-shared']
    flags += (['-static', '-static-libgcc', '-Wl,--no-insert-timestamp']
              if system == 'windows' else ['-fPIC'])
    environment = os.environ.copy()
    if system == 'windows':
        environment['PATH'] = str(Path(resolved).resolve().parent) + os.pathsep + environment.get('PATH', '')
    command = [resolved, *flags, str(root/(name + '.c')), '-o', str(temporary), '-lm']
    try:
        compiled = subprocess.run(command, env=environment, check=False,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, **_subprocess_options())
        if compiled.returncode:
            raise RuntimeError(f'Native {name} compilation failed (exit code {compiled.returncode}):\n'
                               f'{compiled.stdout or "(no compiler output)"}\n'
                               'The previous library was not replaced.')
        validate_library(temporary, REQUIRED_SYMBOLS[name])
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    return output


def reproduce_windows_far(output_dir, compiler=None):
    """Rebuild the published Windows x64 far kernel into a separate directory."""
    root = Path(__file__).resolve().parent
    destination = Path(output_dir).resolve()
    if destination == root:
        raise ValueError('Use a separate output directory to verify the release DLL.')
    destination.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((root.parents[3]/'NATIVE_LIBRARIES.json').read_text(encoding='utf-8'))
    entry = next(e for e in manifest['libraries'] if e['path'].endswith('/ghost_far.dll'))
    source = root/'far.c'
    if hashlib.sha256(source.read_bytes()).hexdigest() != entry['source_sha256']:
        raise RuntimeError('far.c does not match the release manifest. Check the revision and line endings.')
    zig = [compiler] if compiler else [sys.executable, '-m', 'ziglang']
    version = subprocess.check_output([*zig, 'version'], text=True).strip()
    if version != '0.13.0':
        raise RuntimeError(f'This release requires Zig 0.13.0, found {version}.')
    output = destination/'ghost_far.dll'
    with tempfile.TemporaryDirectory(dir=destination) as stage:
        dll = Path(stage)/output.name
        subprocess.run([*zig, 'cc', '-target', 'x86_64-windows-gnu', '-march=x86_64',
                        '-O3', '-ffp-contract=off', '-std=c99', '-shared', '-s',
                        str(source), '-o', str(dll), '-lm'], check=True)
        # Zig 0.13 stamps the COFF header with the current time and rejects
        # --no-insert-timestamp. Restore only the published four-byte time.
        image = bytearray(dll.read_bytes())
        pe = int.from_bytes(image[60:64], 'little')
        if image[:2] != b'MZ' or image[pe:pe+6] != b'PE\0\0\x64\x86':
            raise RuntimeError('Expected a Windows x64 PE image.')
        image[pe+8:pe+12] = entry['coff_timestamp'].to_bytes(4, 'little')
        if hashlib.sha256(image).hexdigest() != entry['sha256']:
            raise RuntimeError('Rebuilt Windows far kernel differs from the release manifest.')
        dll.write_bytes(image)
        if sys.platform == 'win32':
            validate_library(dll, REQUIRED_SYMBOLS['far'])
        os.replace(dll, output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--compiler')
    parser.add_argument('--reproduce-windows-far', action='store_true',
                        help='Rebuild and verify ghost_far.dll with Zig 0.13.0 in a separate --output-dir.')
    args = parser.parse_args()
    if args.reproduce_windows_far:
        if args.output_dir is None:
            parser.error('--reproduce-windows-far requires --output-dir')
        dll = reproduce_windows_far(args.output_dir, args.compiler)
        print(f'Verified release SHA-256 of {dll}')
        return
    for output in build(args.output_dir, args.compiler):
        print(f'Built and load-checked {output}')
    print('Restart Python workers so they load the new native kernels.')


if __name__ == '__main__':
    main()
