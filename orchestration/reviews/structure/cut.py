"""Imports that would cross a cut the wrong way. cut.py CHECKOUT"""
import ast, pathlib, subprocess, sys, collections
top = pathlib.Path(sys.argv[1]); A = 'tools/GHOST/ghost_backend/assembly/'
stay = {'fields', 'line_expansion'}
asm = {'workflow', 'contracts', 'preparation', 'mirrored_placements', 'inspector', 'workload', 'wings', 'create_feature_manifest', 'place_features', 'expand_wing_sections', 'wing_in_mesh', 'components'}
po = {'mesh_estimate', 'coated_skin', 'estimate_advice', 'ray_view'}
def group(stem): return 'GHOST' if stem in stay else 'Assembly' if stem in asm else 'PO' if stem in po else '?'
files = [n for n in subprocess.run(['git', '-C', str(top), 'ls-files', '*.py'], capture_output=True, text=True).stdout.split('\n') if n.startswith('tools/GHOST/ghost_backend') or n.startswith('tools/GHOST/scripts')]
rows = collections.defaultdict(set)
for n in files:
    me = group(pathlib.Path(n).stem) if n.startswith(A) else 'GHOST'
    if me == '?': continue
    for node in ast.walk(ast.parse((top / n).read_text(encoding='utf-8'))):
        pairs = []
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith('ghost_backend.assembly'):
            if node.module == 'ghost_backend.assembly': pairs = [(a.name, '*') for a in node.names]
            else: pairs = [(node.module.split('.')[2], a.name) for a in node.names]
        elif isinstance(node, ast.Import): pairs = [(a.name.split('.')[2], '*') for a in node.names if a.name.startswith('ghost_backend.assembly.')]
        for stem, name in pairs:
            to = group(stem)
            if to != me: rows[me, to].add((n.replace('tools/GHOST/ghost_backend/', ''), stem + '.' + name))
sizes = {g: sum((top / (A + s + '.py')).read_text(encoding='utf-8').count('\n') for s in names) for g, names in (('stays in GHOST', stay), ('Assembly', asm), ('PO', po))}
print(sizes)
for (a, b), r in sorted(rows.items()):
    print(f'== {a} -> {b}: {len(r)}'); 
    if (a, b) in (('GHOST', 'Assembly'), ('GHOST', 'PO'), ('PO', 'Assembly'), ('Assembly', 'PO')):
        for f, x in sorted(r): print('    ', f, '<-', x)
