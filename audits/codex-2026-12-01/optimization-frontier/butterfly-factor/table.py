"""Summarize the scored settings from the corresponding whole-block records."""
import json,sys
from pathlib import Path
d=Path(sys.argv[1])
names=['combined','target','shallow','shallow_tuned','trace','trace_loose','trace_edge']
print('# Sampled-block sensitivity to representation and local tolerance\n')
print('| Record | Channel | BF MiB | Ordinary MiB | BF max trace error | Ordinary max trace error | BF cpu ms / 180 RHS | Ordinary cpu ms / 180 RHS |')
print('|---|---|---:|---:|---:|---:|---:|---:|')
for name in names:
 for pol in ('TE','TM'):
    f=json.loads((d/(name+'_'+pol+'.json')).read_text())
    if name.startswith('trace'):
        b,o=(f['factor_bytes'][k] for k in ('butterfly','ordinary'))
        be,oe=(max(f['error'][k].values()) for k in ('butterfly','ordinary'))
    else:
        b,o=f['butterfly']['storage']['total'],f['ordinary']['factor_bytes']
        be,oe=max(f['butterfly']['scaled_error'].values()),max(f['ordinary']['scaled_error'].values())
    apply=f['application']['median_cpu_s']
    print(f'| {name} | {pol} | {b/2**20:.3f} | {o/2**20:.3f} | {be:.4g} | {oe:.4g} | {1e3*apply["butterfly"]:.2f} | {1e3*apply["ordinary"]:.2f} |')
