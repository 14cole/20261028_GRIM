"""po_solver_all.py CHECKOUT OUT [--jobs N] [--only=PART,PART] [--base=CHECKOUT]: every check of the PO Solver that the reviews of UPD-187 to 235 left behind, for one checkout, each in a process of its own.
Each writes OUT/NAME.txt. At the end one line for each: how long it took, how it ended, and its last line. Compare two versions with: diff -r OUT_OLD OUT_NEW.
--base: also the checks that compare this checkout with an older one. Alone on a machine with four cores and --jobs 3 it takes about half an hour.
PYTHON is the Python that runs this script; it needs GRIM's packages."""
import concurrent.futures, os, pathlib, subprocess, sys, time
arguments = [x for x in sys.argv[1:] if not x.startswith('--')]; options = dict(x[2:].partition('=')[::2] for x in sys.argv[1:] if x.startswith('--') and '=' in x)
tree, out = (pathlib.Path(x).resolve() for x in arguments[:2]); jobs = int(options.get('jobs') or (sys.argv[sys.argv.index('--jobs')+1] if '--jobs' in sys.argv else 2)); base = options.get('base')
if '--jobs' in sys.argv: tree, out = (pathlib.Path(x).resolve() for x in arguments[:2])
here = pathlib.Path(__file__).resolve().parent.parent; R, C = here/'reviews', here/'cross_review/results'; second, fourth, solids = C/'second_round/scripts', C/'fourth_round/scripts/po', C/'fifth_round/scripts/po_solids'; T = str(tree); paths = [T, T+'/tools/GHOST']
own = []                                                           # (name, seconds it may take, PYTHONPATH, where it starts, command)
def add(name, limit, script, *args, path=(), where=None): own.append((name, limit, os.pathsep.join(map(str, path)), where, [str(script), *map(str, args)]))
def plain(name, limit, script, *args): add(name, limit, script, T, *args)
def product(name, limit, script, *args): add(name, limit, script, T, *args, path=paths)
def assembled(name, limit, script, *args): add(name, limit, second/script, T, *args, path=[second, *paths], where='assembled')
def solid(name, limit, script, *args): add(name, limit, solids/script, T, *args, path=[*paths, solids.parent/'po'], where='solids')
# the edge rule (UPD-212)
plain('edge_tab_low_step', 200, R/'UPD-212/low_step_in_tab.py', out/'tab', 0, 1, 5, 20)
for ghz in (1.5, 3): product(f'edge_long_bodies_{ghz:g}', 900, R/'UPD-212/long_bodies.py', ghz)
plain('edge_rounded_block', 900, R/'UPD-212/rounded_block.py')
plain('edge_coated_fin', 600, R/'UPD-212/coated_fin.py')
for kind in ('step', 'back', 'gap'):
    for ghz in (1.5, 3): add(f'edge_low_{kind}_{ghz:g}', 600, fourth/'low_steps.py', T, kind, ghz, path=paths, where=fourth)
add('edge_random_steps', 500, fourth/'random_steps.py', T, 51, 400, 240, path=paths, where=fourth)
plain('edge_turned', 400, R/'PO_rim/turned_bodies.py', 'fins')
# joints between solids (UPD-235)
plain('joint_apart', 400, R/'UPD-235/apart.py', 3, 120)
for seed, more in ((7, ()), (8, ('sunk',)), (9, ('other',)), (10, ('bounces',))): plain(f'joint_fins_{seed}', 400, R/'UPD-235/finned_solids.py', seed, 100, *more)
for ghz in (1.5, 4): plain(f'joint_edges_{ghz:g}', 400, R/'UPD-235/edges_random.py', 21, 110, f'GHZ={ghz:g}')
plain('joint_edges_new', 400, R/'UPD-235/edges_random.py', 22, 110); plain('joint_edges_coated', 400, R/'UPD-235/edges_random.py', 23, 110, 'coated')
plain('joint_rings', 600, R/'UPD-235/rings_and_coatings.py', 5, 200); plain('joint_rings_coated', 600, R/'UPD-235/rings_and_coatings.py', 6, 200, 'coated')
plain('joint_middle', 400, R/'UPD-235/ring_on_middle.py'); plain('joint_layers', 600, R/'UPD-235/thin_layers.py', 1.5)
plain('joint_rockets', 400, R/'UPD-235/rockets_in_db.py', 21, 1.5, 1, 15, 30, 37, 44, 45, 47, 54, 74, 86, 97, 101, 104, 105, 107, 110, 117)
for ghz in (1.5, 3, 6): assembled(f'joint_rims_{ghz:g}', 300, 'po_joint_rims.py', ghz)
# "Solve the round body with GHOST" with bodies of several solids (UPD-216) and beside the origin (UPD-232)
plain('round_other_solids', 600, R/'UPD-216/other_solids.py'); plain('round_other_levels', 1500, R/'UPD-216/other_levels.py', 1.5); plain('round_step_down', 400, R/'UPD-216/step_down.py')
for seed in (6, 7): plain(f'round_random_solids_{seed}', 500, R/'UPD-216/random_solids.py', seed, 400, 200)
for ghz in (1.5, 3): plain(f'round_beside_origin_{ghz:g}', 1200, R/'UPD-216/beside_origin.py', ghz)
assembled('round_outline', 400, 'po_assembled_outline.py'); assembled('round_levels', 1500, 'po_assembled_levels.py', 1.5); assembled('round_coated', 900, 'po_assembled_coated.py', 1.5)
if base: assembled('round_same', 900, 'po_assembled_same.py', out/'same_new.npz', 301, 340); own.append(('round_same_old', 900, os.pathsep.join(map(str, [second, base, base+'/tools/GHOST'])), 'assembled', [str(second/'po_assembled_same.py'), base, str(out/'same_old.npz'), '301', '340']))
for part in ('split', 'whole'): solid(f'solid_fins_{part}', 500, 't6.py', 246, 400, 200, part)
for script in ('t10', 't12', 't27', 't29'): solid(f'solid_{script}', 600, script+'.py')
solid('solid_strips', 600, 't21.py'); solid('solid_random', 500, 'gen.py', 5000, 2000, 200); solid('solid_random_inner', 500, 'genc.py', 5000, 2000, 200)
for high, wide in ((30, 30), (15, 60)): solid(f'solid_conduit_{high}', 600, 't18.py', 1.5, high, wide)
if base: own.append(('same_elsewhere', 1500, '', None, [str(R/'PO_rim/same_elsewhere.py'), base, T]))
wanted = [w for w in (options.get('only') or '').split(',') if w]; own = [o for o in own if not wanted or any(w in o[0] for w in wanted)]
def run(check):
    name, limit, path, where, command = check; folder = where if isinstance(where, pathlib.Path) else out/('work_'+(where or 'plain')); (folder/'out').mkdir(parents=True, exist_ok=True) if not isinstance(where, pathlib.Path) else None; begun = time.time()
    environment = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}; environment.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1', QT_QPA_PLATFORM='offscreen', MPLCONFIGDIR=str(out/'mpl'))
    if path: environment['PYTHONPATH'] = path
    with open(out/(name+'.txt'), 'w') as said:
        try: ended = subprocess.run([sys.executable, '-W', 'ignore', *command], stdout=said, stderr=subprocess.STDOUT, env=environment, cwd=folder, timeout=limit).returncode
        except subprocess.TimeoutExpired: ended = 'TOO LONG'
    lines = [l for l in open(out/(name+'.txt'), errors='replace').read().splitlines() if l.strip()]; line = f'{name:24s} {time.time()-begun:6.0f} s  {"ok" if ended == 0 else f"ENDED WITH {ended}":14s} {lines[-1][:170] if lines else "(said nothing)"}'; print(line, flush=True); return ended == 0
out.mkdir(parents=True, exist_ok=True); begun = time.time()
with concurrent.futures.ThreadPoolExecutor(jobs) as pool: fine = list(pool.map(run, own))
print(f'=== {tree.name}: {sum(fine)} of {len(fine)} checks ended by themselves, {time.time()-begun:.0f} s')
