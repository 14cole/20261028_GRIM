"""What the other files in this folder have in common: some parts of po_solver_all.py on a runner that gives them only the checkout, and everything they print."""
import os, pathlib, subprocess, sys, tempfile
here = pathlib.Path(__file__).resolve().parent


def run(*names, jobs=2):
    out = pathlib.Path(tempfile.mkdtemp())
    ended = subprocess.run([sys.executable, '-W', 'ignore', str(here.parents[2]/'checks/po_solver_all.py'), os.path.abspath(sys.argv[1]), str(out), f'--jobs={jobs}', '--only=' + ','.join(names)]).returncode
    for file in sorted(out.glob('*.txt')): print(f'##### {file.name}'); print(file.read_text(encoding='utf-8', errors='replace'), flush=True)
    sys.exit(ended)
