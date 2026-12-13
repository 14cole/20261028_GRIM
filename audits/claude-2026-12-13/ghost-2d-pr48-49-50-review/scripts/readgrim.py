"""Print amplitudes and certification metadata from production .grim files. usage: readgrim.py ROOT FILE..."""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1])
from ghost_backend.data_tools.cem_tools.grim_native import load_grim, raw_amplitude
def load(path):
    p = load_grim(path); out = {}
    for lab in ('VV', 'HH'):
        try: out[lab] = np.asarray(raw_amplitude(p, lab)).ravel()
        except Exception as e: out[lab] = None
    return p, out
if __name__ == '__main__':
    for f in sys.argv[2:]:
        p, a = load(f); print(f.split('/')[-1], {k: (v.shape, v.dtype) for k, v in p.items() if k not in ()})
        for k, v in p.items():
            if v.dtype.kind in 'US' and v.size == 1 and len(str(v)) > 2:
                s = str(v.item() if v.shape == () else v.ravel()[0]); print('  ', k, ':', s[:1500])
        print(a)
