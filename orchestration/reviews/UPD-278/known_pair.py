"""known_pair.py OLD.txt NEW.txt: two logs of known.py side by side: per body the share within 1 and 3 dB, the largest miss, the worst mean and phase."""
import re, sys
def read(path):
    bodies, name, unknowns = {}, None, 0
    for line in open(path, errors="replace"):
        if m := re.match(r"== (\S+): .*?most unknowns ([\d,]+)", line): name = m[1]; bodies[name] = [int(m[2].replace(",", "")), []]
        if name and (m := re.search(r"(VV|HH) within 1 dB\s+([\d.]+)%\s+3 dB\s+([\d.]+)%\s+most\s+([\d.]+) dB.*mean ([+-][\d.]+)\s+phase \S+ up to ([\d.]+)", line)): bodies[name][1].append(tuple(map(float, m.groups()[1:])))
    return bodies
a, b = read(sys.argv[1]), read(sys.argv[2])
for name in a:
    if name not in b: print(name, "only in the first"); continue
    row = []
    for d in (a, b):
        n, r = d[name]; row.append((n, sum(x[0] for x in r) / len(r), sum(x[1] for x in r) / len(r), max(x[2] for x in r), max(abs(x[3]) for x in r), max(x[4] for x in r), len(r)))
    x, y = row
    print(f"{name:16s} {x[0]:6,} -> {y[0]:6,}  1 dB {x[1]:6.2f} -> {y[1]:6.2f}%  3 dB {x[2]:6.2f} -> {y[2]:6.2f}%  most {x[3]:5.2f} -> {y[3]:5.2f} dB  mean at most {x[4]:.2f} -> {y[4]:.2f}  phase at most {x[5]:.1f} -> {y[5]:.1f} deg  ({x[6]} lines)")
