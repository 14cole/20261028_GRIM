"""FMM study on Windows: does its C part build when gcc's folder is not on PATH, and when several processes build at once?

    python gcc_off_path.py CHECKOUT [PROCESSES]

On a GitHub runner it first installs MSYS2's gcc, the one that needs its own folder on PATH. Anywhere else it installs nothing.
"""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CHILD = '''
import sys, time
sys.path.insert(0, sys.argv[1])
import native
while time.time() < float(sys.argv[2]): time.sleep(.001)
try:
    native.library()
except BaseException as error:
    print("FAILED", type(error).__name__, " ".join(str(error).split())[:160] or "without a message")
else:
    print("built and loaded")
    sys.stdout.flush(); time.sleep(4)          # the library stays loaded while the other processes finish
'''


def run(what, path, processes):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        env = dict(os.environ, PATH=path, TEMP=folder, TMP=folder, TMPDIR=folder, OPENBLAS_NUM_THREADS='1')
        env.pop('CC', None)
        start = str(time.time() + 6)
        found = [subprocess.Popen([sys.executable, '-W', 'ignore', '-c', CHILD, str(study), start], env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(processes)]
        said = [p.communicate(timeout=180)[0].strip().splitlines()[-1] for p in found]
        left = sorted(p.name for p in Path(folder).rglob('native-*'))
    print(f'{what}:')
    for line in sorted(set(said)):
        print(f'   {said.count(line)} of {processes}  {line}')
    print('   left in the folder:', ', '.join(left) or 'nothing')


tree = Path(sys.argv[1]).resolve()
study = tree / 'tools/GHOST/studies/fmm_backend'
processes = int(sys.argv[2]) if len(sys.argv) > 2 else 8
gcc = Path('C:/msys64/ucrt64/bin')
if os.name == 'nt' and os.environ.get('GITHUB_ACTIONS'):
    subprocess.run(['C:/msys64/usr/bin/bash.exe', '-lc', 'pacman -Sy --noconfirm --needed mingw-w64-ucrt-x86_64-gcc'],
                   check=True, stdout=subprocess.DEVNULL)
print('MSYS2 gcc:', (gcc / 'gcc.exe').is_file())
windows = os.environ.get('SystemRoot', 'C:/Windows')
plain = os.pathsep.join([str(Path(sys.executable).parent), f'{windows}/System32', windows]) if os.name == 'nt' else '/usr/bin:/bin'
run('gcc not on PATH, one process', plain, 1)
run('gcc on PATH, several processes at once', str(gcc) + os.pathsep + plain, processes)
run('gcc not on PATH, several processes at once', plain, processes)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
    env = dict(os.environ, PATH=plain, TEMP=folder, TMP=folder, TMPDIR=folder, OPENBLAS_NUM_THREADS='1')
    env.pop('CC', None)
    done = subprocess.run([sys.executable, '-m', 'unittest', 'tests.test_twod_fmm_study'], cwd=tree / 'tools/GHOST', env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
print("the study's own tests, gcc not on PATH:", ' '.join(done.stdout.strip().splitlines()[-3:]))
