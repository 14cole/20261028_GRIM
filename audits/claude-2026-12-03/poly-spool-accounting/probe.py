"""Controlled byte-count probe of retained-operator accounting.

python probe.py --root <GHOST tree> --kind spooled|streamed --out results/<name>.json [--grant-mib G] [--trim]

Builds an operator with GHOST's own classes from hand-made dense tiles (4,096 unknowns, tile 128,
1,024 tiles of 262,144 bytes), then saves it with RetainedOperatorSpool and restores it.
At each stage it records the ledger charge, the bytes of arrays really held, and RSS.
With --grant-mib the explicit RAM grant is lowered to G just before restore().
"""
import argparse, json, os, sys, tempfile
ap = argparse.ArgumentParser()
ap.add_argument('--root', required=True); ap.add_argument('--kind', required=True, choices=('spooled', 'streamed'))
ap.add_argument('--out', required=True); ap.add_argument('--grant-mib', type=float, default=None)
ap.add_argument('--trim', action='store_true', help='release freed heap before restore()')
ap.add_argument('--n', type=int, default=4096)
a = ap.parse_args()
os.environ['GHOST_MAX_SOLVE_GB'] = '4'
os.environ['GHOST_COMPRESSED_STORAGE_MIB'] = '2048'
sys.path.insert(0, os.path.join(a.root, 'tools', 'GHOST'))
import numpy as np, psutil
from types import SimpleNamespace
from ghost_backend.execution import memory_budget
from ghost_backend.execution.memory_budget import payload_bytes
from ghost_backend.compressed.operator import StreamedOperator
from ghost_backend.compressed.polarization_cache import SpooledOperator
from ghost_backend.compressed.retained_storage import RetainedOperatorSpool
from ghost_backend.execution.memory import release_free_heap

T = 128; n = a.n
oracle = SimpleNamespace(n=n, calls=0, entries=0, dropped_routes=0)
xy = np.column_stack([np.arange(n, dtype=float), np.zeros(n)])
rows = []; work = tempfile.mkdtemp(prefix='probe-')
rss = lambda: psutil.Process().memory_info().rss

def live(op):
    return sum(v.nbytes for p in op.tiles.values() if p is not None for v in p if v is not None)

with memory_budget.scope() as ledger:
    def stage(name, op, M, extra=None):
        ledger.limit()
        row = dict(stage=name, charged=payload_bytes(op), metadata=M, live_tile_bytes=live(op),
            ledger_numeric=round(ledger.last['owned_numeric_gib'] * 2**30), rss_growth=rss() - ledger.baseline_rss)
        row['charged_minus_metadata_minus_live'] = row['charged'] - M - row['live_tile_bytes']
        row.update(extra or {}); rows.append(row); return row

    kw = dict(tile=T, budget=2 * 1024**3, assemble=False)
    op = SpooledOperator(oracle, xy, directory=work, **kw) if a.kind == 'spooled' else StreamedOperator(oracle, xy, **kw)
    M = op.bytes
    g = len(op.groups); rng = np.random.default_rng(7); zero = np.zeros(T)
    stage('0 empty', op, M)
    for j in range(g):
        for i in range(g):
            block = rng.standard_normal((T, T)) + 1j * rng.standard_normal((T, T))
            op.store_tile((i, j, block.nbytes, (block, None), False, (zero,) * 9))
    op.finalize(oracle); P = op.bytes - M
    if a.kind == 'spooled':
        stage('0b built, first spool on disk (never loaded)', op, M)
        op.load()
    probe = np.arange(n) / n + 1j
    before = op.matmul(probe)
    stage('A loaded, before the second save', op, M)
    kept = RetainedOperatorSpool(op, work)
    stage('B tiles on disk', op, M)
    if a.trim: release_free_heap(); stage('B after heap release', op, M)
    result = dict(kind=a.kind, root=a.root, unknowns=n, tiles=g * g, metadata_bytes=M, payload_bytes=P,
                  grant_mib=a.grant_mib, trim=a.trim)
    if a.grant_mib is not None:
        os.environ['GHOST_MAX_SOLVE_GB'] = repr(a.grant_mib / 1024)
    seen = [0]; real = memory_budget.admit_reload
    def watched(payload, workspace=16 * 1024**2):
        # called once before the first tile, then once before each tile
        k = len(op.tiles)
        if seen[0] and k in (g * g // 4, g * g // 2, 3 * g * g // 4):
            stage('C restore, %d tiles back' % k, op, M, dict(reload_request=payload))
        seen[0] += 1
        return real(payload, workspace)
    memory_budget.admit_reload = watched
    try:
        restored = kept.restore()
        stage('D restored', restored, M)
        result.update(restore='loaded', identical_product=bool(np.array_equal(restored.matmul(probe), before)))
    except MemoryError as exc:
        check = ledger.events[-1] if ledger.events else {}
        result.update(restore='refused', message=str(exc), refused_after_tiles=len(op.tiles),
            check={k: check.get(k) for k in ('additional_allocation_gib', 'limit_gib', 'owned_numeric_gib',
                'binding_constraint', 'stable_reservation_gib', 'reserved_usage_after_reload_gib')})
        stage('refused', op, M)
    result['stages'] = rows
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
json.dump(result, open(a.out, 'w'), indent=1)
print(a.kind, os.path.basename(a.root), 'grant', a.grant_mib, 'trim', a.trim, '->', result['restore'], result.get('message', ''))
print(' M=%d P=%d' % (M, P))
for r in rows:
    print('  %-46s charged=%11d live=%11d excess=%11d rss+=%5.0f MiB' % (r['stage'], r['charged'], r['live_tile_bytes'],
        r['charged_minus_metadata_minus_live'], r['rss_growth'] / 2**20))
