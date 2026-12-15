"""Build the scalar far-panel path in a private directory and require native tests."""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    root = Path(__file__).resolve().parents[1]
    native = Path('ghost_backend/twod/assembly/native')
    if sys.platform == 'win32':
        compiler = [sys.executable, '-m', 'ziglang', 'cc', '-target',
                    'x86_64-windows-gnu', '-march=x86_64', '-s']
        library = native / 'ghost_far.dll'
    elif sys.platform == 'linux':
        compiler = ['gcc', '-fPIC']
        library = native / 'libghost_far.so'
    else:
        raise SystemExit('This check needs Windows x64 or Linux x86-64.')
    with TemporaryDirectory() as directory:
        stage = Path(directory)
        for folder in ('ghost_backend', 'scripts', 'tests'):
            shutil.copytree(root / folder, stage / folder,
                            ignore=shutil.ignore_patterns('__pycache__', library.name))
        subprocess.run([*compiler, '-O3', '-std=c99', '-ffp-contract=off',
                        '-DGHOST_NO_AVX', '-shared', str(native / 'far.c'),
                        '-o', str(library), '-lm'], check=True, cwd=stage)
        # Start fresh so a previously loaded DLL cannot mask the staged kernel.
        subprocess.run([sys.executable, '-c', VERIFY, str(library)], cwd=stage, check=True)


VERIFY = """
import sys
import unittest
from ghost_backend.twod.assembly.native import far, library_path
from ghost_backend.twod.assembly.native.build import validate_library, REQUIRED_SYMBOLS

path = library_path('far').resolve()
# Windows can spell the temporary directory with a short name. Check the
# actual file against the compiler output even if the path spellings differ.
if not path.samefile(sys.argv[1]):
    raise RuntimeError(f'Expected the staged native library, got {path}.')
validate_library(path, REQUIRED_SYMBOLS['far'])
if far.library() is None or far.flux_library() is None:
    raise RuntimeError('Scalar far or direct flux entry point unavailable.')
print('Loaded scalar panel kernel', path, flush=True)
suite = unittest.TestSuite()
for name in ('test_twod_far_accumulation.py', 'test_twod_direct_flux.py'):
    cases = unittest.TestLoader().discover('tests', pattern=name)
    if not cases.countTestCases():
        raise RuntimeError('No tests discovered for ' + name)
    suite.addTests(cases)
result = unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful() or result.skipped:
    raise SystemExit(1)
"""


if __name__ == '__main__':
    main()
