"""Reviewer's replay of the two Windows admissions through main's ledger and spool admission (mock telemetry, no large allocation),
then a random challenge of the published bounded-credit rule.   usage: ledger.py TREE CLOUD_SCRIPTS_DIR OUT.json"""
import sys, json, copy, random
tree, cl, out = sys.argv[1:4]
sys.path[:0] = [tree, cl]
from contextlib import ExitStack
from unittest.mock import patch
from ghost_backend.twod import solver as ss
from ghost_backend.execution import memory as mem, memory_budget as mb, dense_memory as dm
from ghost_backend.linalg.residual_spool import ResidualSpool
import ownership
G = 1024**3; N = 22794; MAT = 16*N*N
class M:
    nbytes = MAT
    def __len__(self): return N
rows = min(N, max(ResidualSpool.min_block_rows, ResidualSpool.block_bytes//(16*N)))
PLAN = dict(model=dm.MODEL, system_dofs=N, process_baseline_bytes=128*1024**2, angle_batch_size=256, residual_storage='disk',
            residual_spool_workspace_bytes=32*N*rows, phase_bytes=dict(factorization=9791972928, solve=9791972928, assembly=9300000000))
res = dict(spool_rows=rows, matrix_bytes=MAT, workspace=64*1024**2 + 192*N*256 + 32*N*rows)

def run(entry_private, entry_rss, initial_commit, initial_ram, now_private, now_rss, free_commit, free_ram, caps, *, registered=0, shared=False,
        pending=0, before=None, variant='main', width=256):
    """Return main's headroom and decision, and optionally a credit variant."""
    t = dict(private=entry_private, rss=entry_rss, commit=initial_commit, ram=initial_ram)
    class Reg: resident_bytes = registered
    with ExitStack() as st:
        w = lambda a, b, f: st.enter_context(patch.object(a, b, f))
        w(mb, 'reservation_caps', lambda: dict(caps)); w(mb, 'process_memory', lambda: (t['rss'], t['private']))
        w(ss, '_process_rss_bytes', lambda: t['rss']); w(ss, '_detect_available_gb', lambda: t['ram'])
        w(mem, 'windows_available_commit_bytes', lambda: t['commit']); w(mem, 'windows_system_commit', lambda: None)
        led = st.enter_context(mb.scope()); led.plan = copy.deepcopy(PLAN); led.plan['angle_batch_size'] = width
        if shared: led.shared_process = True
        if registered: obj = Reg(); led.register(obj)
        led.pending_construction_bytes = pending
        t.update(private=now_private, rss=now_rss, commit=free_commit, ram=free_ram)
        old = dm._spool_headroom(MAT); last = dict(led.last); reserve = max(led.cohort['commit_reserve'], .1*(led.initial_commit or 0.))
        new = old
        if variant == 'bounded': new = ownership.bounded(led, old, MAT, before if before is not None else entry_private)
        if variant == 'growth_only' and now_private is not None and entry_private is not None:   # deliberately unsafe comparison: credit all private growth
            new = old + max(0, now_private - entry_private)
        def decide(av):
            led.plan = copy.deepcopy(PLAN); led.plan['angle_batch_size'] = width
            try:
                with patch.object(dm, '_spool_headroom', lambda _: av): dm.admit_spool(M())
                return led.plan['angle_batch_size']
            except MemoryError: return 0
        resident = max(MAT, now_rss)
        return dict(old=old, new=new, old_width=decide(old), new_width=decide(new), binding=last['binding_constraint'], limits=last['limits_gib'],
                    credited_commit=last['credited_commit_gib'], credited_resident=last['credited_resident_gib'], numeric=last['owned_numeric_gib'],
                    reserve=reserve, resident=resident, true_commit_headroom=None if free_commit is None else free_commit - reserve*G)

# ---- trace 1 (rejection record c2187d4f): reported rss 7.9590, free commit 8.3923, credit 0.125, live commit limit 6.8574, cap 12
r1 = 8.3923 + .125 - 6.8574            # commit reserve implied by the reported limit
a = run(round(.2*G), round(.2*G), round(10*r1*G), 22., round(.2*G)+MAT, round(7.9590*G), round(8.3923*G), 12., dict(explicit_ram_budget=12.))
res['trace1'] = dict(a, reported_available=-1182799053, reported_limit=6.8574, implied_reserve_gib=r1)
# ---- trace 2 (admission record 97e00387): exact counters; reserve implied by the reported 6.977759 limit is unknown without free commit, so scan it
t2 = {}
for free_mib in (8534, 8717, 8779, 9000):          # minimum observed system free commit, and three later-consistent values
    r = free_mib/1024 + .125 - 6.977759
    for variant in ('main', 'bounded', 'growth_only'):
        for before in (256413696, 256413696+400787904):
            b = run(256413696, 74547200, round(10*r*G), 22., 8970264576, 8518688768, free_mib*1024**2, 16.100194-7.933647+2.2, dict(explicit_ram_budget=12.), variant=variant, before=before)
            t2[f'{free_mib}/{variant}/{before}'] = dict(b, implied_reserve_gib=r)
res['trace2'] = t2; res['trace2_reported'] = dict(available=-1026377318.4, needed=1234161664, limits=[12, 16.100194, 6.977759], resident=7.933647, credit=.125)
# ---- random challenge of the bounded rule
rng = random.Random(20261221); stats = dict(cases=0, raised=0, wider=0, full=0, violations=[], excluded_changed=0, growth_only_over=0)
for i in range(20000):
    entry = rng.randrange(50, 2000)*1024**2; grow = rng.choice([0, rng.randrange(0, 12*G), MAT, MAT + rng.randrange(0, 2*G)])
    initc = rng.choice([None, rng.randrange(1, 40)*G]); rss = rng.choice([rng.randrange(0, 10*G), round(7.96*G), MAT + rng.randrange(0, G)])
    freec = rng.choice([None, rng.randrange(0, 20*G)]); ram = rng.choice([None, rng.uniform(.2, 30)]); cap = rng.choice([6., 8., 9.5, 12., 16., 64.])
    kw = dict(registered=rng.choice([0, 0, 0, 10**6]), shared=rng.random() < .1, pending=rng.choice([0, 0, 0, 4096]))
    priv = rng.choice([None, entry + grow]); before = entry + rng.choice([0, rng.randrange(0, 3*G)])
    try:
        b = run(entry, entry, initc, 22., priv, rss, freec, ram, dict(explicit_ram_budget=cap), variant='bounded', before=before, **kw)
        g = run(entry, entry, initc, 22., priv, rss, freec, ram, dict(explicit_ram_budget=cap), variant='growth_only', **kw)
    except Exception as e:
        stats['raised'] += 1; stats.setdefault('raise_kinds', {}).setdefault(type(e).__name__, 0); stats['raise_kinds'][type(e).__name__] += 1; continue
    stats['cases'] += 1; bad = []
    if b['new'] < b['old'] - 1: bad.append('decreased')
    if b['new'] > b['old']:
        stats['raised_headroom'] = stats.get('raised_headroom', 0) + 1
        if b['true_commit_headroom'] is None or b['new'] > b['true_commit_headroom'] + 1: bad.append('exceeds free commit minus reserve')
        others = [v for k, v in b['limits'].items() if k != 'live_commit_headroom']
        if b['new'] + b['resident'] > min(others)*G + 2: bad.append('exceeds another ceiling')
        if b['new'] - b['old'] > min(MAT, max(0, (priv or 0) - max(entry, before))) + 1: bad.append('credit above matrix or growth')
        if kw['registered'] or kw['shared'] or kw['pending'] or priv is None or freec is None or ram is None or initc is None: bad.append('credit in an excluded state')
    if b['new_width'] < b['old_width']: bad.append('narrower')
    stats['wider'] += b['new_width'] > b['old_width']; stats['full'] += b['new_width'] == 256 and b['old_width'] < 256
    if g['true_commit_headroom'] is not None and g['new'] > g['old'] and g['new'] > g['true_commit_headroom'] + 1: stats['growth_only_over'] += 1
    if bad and len(stats['violations']) < 10: stats['violations'].append(dict(i=i, bad=bad, old=b['old'], new=b['new'], limits=b['limits']))
    stats['violation_count'] = stats.get('violation_count', 0) + bool(bad)
res['challenge'] = stats
# ---- narrowing boundary on main's own function
need = res['workspace']; res['narrowing'] = {}
for w in (256, 255, 194, 2, 1, 0):
    av = need - (256-w)*192*N
    led_out = []
    with ExitStack() as st:
        st.enter_context(patch.object(mb, 'reservation_caps', lambda: dict(explicit_ram_budget=12.)))
        led = st.enter_context(mb.scope())
        for delta in (0, -1):
            led.plan = copy.deepcopy(PLAN)
            try:
                with patch.object(dm, '_spool_headroom', lambda _: av+delta): dm.admit_spool(M())
                led_out.append(led.plan['angle_batch_size'])
            except MemoryError: led_out.append(0)
    res['narrowing'][str(w)] = dict(available=av, admitted_exact=led_out[0], admitted_one_byte_less=led_out[1])
json.dump(res, open(out, 'w'), indent=1, default=str)
print(json.dumps({k: res[k] for k in ('spool_rows', 'workspace', 'narrowing')}))
print('trace1', {k: res['trace1'][k] for k in ('old', 'old_width', 'binding', 'limits', 'credited_commit', 'implied_reserve_gib')})
for k, v in t2.items(): print('trace2', k, round(v['old'], 1), round(v['new'], 1), v['old_width'], v['new_width'], v['binding'], round(v['true_commit_headroom']), {a: round(b, 6) for a, b in v['limits'].items()})
print({k: v for k, v in stats.items()})
