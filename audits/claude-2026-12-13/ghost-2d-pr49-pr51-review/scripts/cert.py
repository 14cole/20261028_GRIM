"""Summarise production certified results. usage: cert.py ROOT RESULTS_DIR [dump]"""
import sys, json, glob, numpy as np
sys.path.insert(0, sys.argv[1])
from ghost_backend.data_tools.cem_tools.grim_native import load_grim
def walk(d, path=''):
    if isinstance(d, dict):
        for k, v in d.items(): yield from walk(v, path + '/' + str(k))
    else: yield path, d
def load(f):
    p = load_grim(f); a = (p['rcs_amp_real'] + 1j*p['rcs_amp_imag'])[:, 0, 0, :]
    pol = [str(x) for x in p['polarizations']]; meta = json.loads(str(p['solver_metadata_json']))
    return {pol[i]: a[:, i] for i in range(len(pol))}, meta
if __name__ == '__main__':
    for f in sorted(glob.glob(sys.argv[2] + '/**/*.grim', recursive=True)):
        amp, meta = load(f); print('==', f.split('/')[-1])
        if len(sys.argv) > 3:
            for path, v in walk(meta):
                if any(s in path.lower() for s in ('certif', 'mesh_', 'converge', 'accuracy', 'tolerance', 'delta', 'error')) and not isinstance(v, list): print('   ', path[-110:], '=', str(v)[:120])
