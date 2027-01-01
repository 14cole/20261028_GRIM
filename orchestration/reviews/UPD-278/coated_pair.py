"""coated_pair.py OLD.txt[,OLD2.txt] NEW.txt[,NEW2.txt]: two logs of coated_round.py, case by case and together."""
import re, sys
import numpy as np
line = re.compile(r'^(\S+)\s+(\S+)\s+([\d.]+)\s+([+-][\d.]+)j\s+([\d.]+) GHz \| off ([\d.]+)% \| VV 1 dB\s+([\d.]+)% 3 dB\s+([\d.]+)% most\s+([\d.]+) at\s+(-?\d+) \(within 20 dB of the peak ([\d.]+)\).*?\| HH 1 dB\s+([\d.]+)% 3 dB\s+([\d.]+)% most\s+([\d.]+) at\s+(-?\d+) \(within 20 dB of the peak ([\d.]+)\)')
def read(names):
    out = {}
    for name in names.split(','):
        for l in open(name, errors='replace'):
            m = line.match(l.strip())
            if m: out[m[1], m[2], float(m[5])] = [float(x) for x in m.groups()[5:]]
    return out
old, new = read(sys.argv[1]), read(sys.argv[2])
both = [k for k in new if k in old]
print(f'{len(old)} and {len(new)} lines, {len(both)} in both')
by = {}
for k in both: by.setdefault(k[:2], []).append(k)
def sums(table, keys):
    a = np.array([table[k] for k in keys])
    return a[:, [1, 6]].mean(), a[:, [2, 7]].mean(), a[:, [2, 7]].min(), a[:, [3, 8]].max(), a[:, [5, 10]].max(), a[:, 0].max()
print(f'{"body":20s}{"coating":22s} |   within 1 dB    |   within 3 dB    | least within 3 dB | most in strong looks')
for g, keys in by.items():
    o, n = sums(old, keys), sums(new, keys)
    print(f'{g[0]:20s}{g[1]:22s} | {o[0]:6.1f} -> {n[0]:6.1f} | {o[1]:6.1f} -> {n[1]:6.1f} | {o[2]:6.1f} -> {n[2]:6.1f}  | {o[4]:5.2f} -> {n[4]:5.2f} dB' + ('   <---- worse' if n[4] > o[4] + .15 or n[1] < o[1] - .3 else ''))
for what, keys in (('all', both), ('without the ball with 377 ohm', [k for k in both if k[:2] != ('ball', '377')]), ('without 377 ohm', [k for k in both if '377' not in k[1]])):
    if keys:
        o, n = sums(old, keys), sums(new, keys)
        print(f'=== {what}: {len(keys)} lines, within 1 dB {o[0]:.2f} -> {n[0]:.2f}%, within 3 dB {o[1]:.2f} -> {n[1]:.2f}%, least {o[2]:.1f} -> {n[2]:.1f}%, most in strong looks {o[4]:.2f} -> {n[4]:.2f} dB')
