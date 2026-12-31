"""same_file.py CHECKOUT FOLDER: GHOST's run "Fastener in a flat skin", solved and saved as a script does (10 GHz, a head 0.001 in proud, and one with a dry slit through its coating).
same_file.py compare OLD_FOLDER NEW_FOLDER: is every array of the two files the same, and what did the update add?"""
import json, os, sys
import numpy as np
if sys.argv[1] == 'compare':
    for name in sorted(os.listdir(sys.argv[2])):
        a, b = (np.load(os.path.join(f, name), allow_pickle=False) for f in sys.argv[2:4]); both = [k for k in a.files if k in b.files]
        other = [k for k in both if a[k].dtype != b[k].dtype or a[k].shape != b[k].shape or a[k].tobytes() != b[k].tobytes()]
        print(f'{name}: {len(both)} entries, not the same: {other or "none"}; only before: {[k for k in a.files if k not in b.files] or "none"}; only now: {[(k, str(b[k])[:330]) for k in b.files if k not in a.files]}')
        for k in other:
            if k.endswith('_json'):
                x, y = json.loads(str(a[k])), json.loads(str(b[k])); told = []
                def walk(u, v, path=''):
                    if isinstance(u, dict) and isinstance(v, dict): [walk(u.get(i), v.get(i), path + '/' + str(i)) for i in sorted(set(u) | set(v))]
                    elif isinstance(u, list) and isinstance(v, list) and len(u) == len(v): [walk(i, j, path + f'[{n}]') for n, (i, j) in enumerate(zip(u, v))]
                    elif u != v: told.append(f'{path}: {str(u)[:60]} -> {str(v)[:60]}')
                walk(x, y); print('   ', k, len(told), 'values differ:', '; '.join(told)[:900])
            else: print('   ', k, str(a[k])[:200], '|', str(b[k])[:200])
    sys.exit()
tree, folder = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); here = os.path.dirname(os.path.abspath(__file__)); names = sys.argv; sys.argv = names[:2]
sys.path[:0] = [tree + '/tools/GHOST', tree, here + '/../UPD-264', here + '/../../cross_review/results/second_round/scripts']; sys.dont_write_bytecode = True; os.makedirs(folder, exist_ok=True)
import small_fasteners as s
from ghost_backend.bor.fastener import solve_fastener_rcs_bor
from ghost_backend.io.solver_export import export_solver_result
for name, file in (('head 0.001 proud', 'head'), ('coated head, dry slit 0.005 wide through the coating', 'coated')):
    parts, media = s.CASES[name]; drawing = s.snapshot(parts, dielectrics=media)
    out = solve_fastener_rcs_bor(drawing, [10.], list(np.arange(0., 91., 5.)), geometry_units='inches', mesh_certification=False)
    print(name, export_solver_result(out, os.path.join(folder, file + '.grim'), source_path='drawing.geo', history='', context=dict(solver_kind='bor', snapshot=drawing, units='inches')))
