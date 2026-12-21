"""Format timing data. Uses compact results only."""
import json
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parents[1]
def read(f):
    return json.loads(f.read_text())
def fmt(values,n):
    return f'{median(values):.{n}f} ({min(values):.{n}f}–{max(values):.{n}f})'
def line(case,arm):
    runs=[read(root/'timed'/f'{case}-{arm}-{i}.json')for i in range(3)]
    p=root/'raw'/f'{case}-{arm}-ok.json'
    if arm=='stock-none':p=root/'raw'/f'{case}-stock.json'
    if not p.exists():p=root/'extension'/'solves'/f'{case}-{arm}.json'
    a=read(p)
    assert all(t['digest']==a['digest'] for t in runs)
    # H-matrix reports the same geometry counter on both channels.
    coeff=a['requests']/(2 if a['backend']=='cpu_hmatrix' else 1)
    label='H' if a['backend']=='cpu_hmatrix' else 'tiles'
    ranks='/'.join(map(str,a['ranks'])) if label=='H' else 'n/a'
    wall=[r['wall']for r in runs]
    rss=[r['rss']for r in runs]
    asm,lu=[median(t['stages'][k]for t in runs) for k in ['compressed_assembly','factorization']]
    err=max(max(b['total'][:2]) for b in a['checks'])
    print(f'| {arm} | {label} | {fmt(wall,2)} | {fmt(rss,1)} | {asm:.2f} | {lu:.2f} | {a["retained"]:.2f} | {coeff/1e6:.3f} | {ranks} | {a["inverse"]} | {err:.3g} | {a["over"]} |')
    return median(wall),median(rss)
print("""# Matched solver runs

48 fresh Linux processes, one thread, three orderings per case. Medians with full ranges. Wall time includes assembly, any recovery, condition estimation, both channels and all 361 directions. Audit instruments were absent from timing. Every field digest is compared to a separate same-mesh audited run. An H result uses hierarchical compression. Tile results include an abandoned hierarchical attempt in wall time. Phase timers can overlap. Operator storage is the sum of retained bytes. Queries are in millions of coefficient positions as reported by the final factors, counting a shared hierarchical query once. Tiled counts may omit rejected assembly work. A zero tile rank in metadata is marked unavailable.

* stock-none is the ordinary solve. repair-none and columns-none add the extra check to it.
* local is the same deliberately hidden list error across three arms. fallback-local uses the row probe and tiles. repair-local uses the row probe and replaces both partner lists. columns-local uses the column check and confirms with complete rows before replacement.
* stockhit is an induced error visible to the original holdout. stock-stockhit follows existing fallback. repair-stockhit uses the paired replacement without additional screening after the original rejection.
* Worst BE is the larger of the independently computed physical and equilibrated backward errors. Field misses count columns above 1e−10 of the dense channel peak. Keep both numerical and resource costs in the interpretation.
""")
for case,title in [('lobes0','Lobed inclusion, 1,296 unknowns'),('sister0','Two separated bodies, 1,168 unknowns')]:
    print('##',title)
    print("""
| Arm | Route | Wall s | Peak MiB | Assembly s | Factor s | Stored MiB | Queries M | H rank VV/HH | Inverse rank | Worst BE | Field misses |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|""")
    table={k:line(case,k) for k in ['stock-none','repair-none','columns-none','fallback-local','repair-local','columns-local','stock-stockhit','repair-stockhit']}
    print()
    for k,ref in [('repair-none','stock-none'),('columns-none','stock-none'),('repair-local','fallback-local'),('columns-local','fallback-local'),('repair-stockhit','stock-stockhit')]:
        t,r=[100*(x/y-1) for x,y in zip(table[k],table[ref])]
        print(f'* {k} vs {ref} changed median time by {t:+.1f}% and peak by {(0.0 if abs(r)<0.05 else r):+.1f}%.')
    print()
print('These comparisons measure specific injected events. An incident rate and the joint cost of detection, rejection and unsuccessful repair are needed to estimate total throughput on a general sweep. Three repetitions on one host cannot establish small speed differences.')
