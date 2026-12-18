"""Low-frequency over-meshing test: fixed mesh of two concentric cylinders (R=0.1 m, A=0.045 m, shell 3.4-0.08j, core 400), 1 GHz down to 0.001 GHz.
Compares solver amplitudes with the independent series in cser.py (functions re-used by running that file per frequency).
usage: lowc.py CSER.py OUT_JSON_DIR NPZ_DIR"""
import sys, json, subprocess, re, numpy as np
cser, a, z = sys.argv[1:4]
for t in ('low_cc400_dense', 'low_cc400_compressed'):
    d = np.load(f'{z}/{t}.npz', allow_pickle=True); A = d['amp']; f = d['freq']; j = json.load(open(f'{a}/{t}.json')); pf = j['per_frequency']
    for i, fr in enumerate(f):
        out = subprocess.run([sys.executable, cser, '0.1', '0.045', repr(float(fr)), '3.4', '-0.08', '400', '0'], capture_output=True, text=True).stdout
        m = re.search(r'E-par (\S+) H-par (\S+)', out); s = [complex(m.group(1)), complex(m.group(2))]; best = []
        for c in range(2):
            v = A[i, :, c]; b = min((abs(v-(np.conj(k*t) if cj else k*t)).max()/abs(t*4), n) for n, t in (('E', s[0]), ('H', s[1])) for k in (4j, -4j, 4, -4) for cj in (0, 1))
            best.append((b[0], b[1], float(abs(v-v.mean()).max()/abs(v).mean())))
        p = pf[[k for k in pf if abs(float(k)-fr) < 1e-12][0]]
        print(t[10:], 'f=%g GHz' % fr, 'panels/wavelength(free space)=%.0f' % (299792458./(fr*1e9)/(2*np.pi*0.1/768)), 'cond=%.2e' % p['condition'], 'rank', p.get('max_rank'), 'series diff: ' + ' '.join('%s %.1e (angle spread %.0e)' % (b[1], b[0], b[2]) for b in best), '|amp|=%.2e,%.2e' % (abs(A[i, 0, 0]), abs(A[i, 0, 1])))
