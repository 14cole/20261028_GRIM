"""Every import between the files that move (move_table.py) and those that stay. edges.py CHECKOUT, before the move"""
import ast, collections, os, sys
from move_table import BACKEND, MODULES
root = sys.argv[1]
def module(path):
    p = path[:-3]
    return ('ghost_backend.' + p[len(BACKEND):] if p.startswith(BACKEND) else p).replace('/', '.')
paths = [os.path.relpath(os.path.join(d, n), root) for base in ('GRIM_Backend', 'tools') for d, _dirs, names in os.walk(os.path.join(root, base))
         if '__pycache__' not in d for n in names if n.endswith('.py')]
known = {module(p): p for p in paths}; edges = collections.defaultdict(set)
for path in paths:
    me = module(path)
    for node in ast.walk(ast.parse(open(os.path.join(root, path), encoding='utf-8').read())):
        to = []
        if isinstance(node, ast.ImportFrom):
            mod = node.module or ''
            if node.level: mod = '.'.join(me.split('.')[:-node.level] + ([mod] if mod else []))
            for a in node.names: to.append((f'{mod}.{a.name}', '') if f'{mod}.{a.name}' in known else (mod, a.name))
        elif isinstance(node, ast.Import): to = [(a.name, '') for a in node.names]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in known and '.' in node.value: to = [(node.value, '"text"')]
        for m, name in to:
            if m in known: edges[me, m].add((name, node.lineno))
if __name__ == '__main__':
    say = lambda names: ', '.join(f'{n or "module"}:{l}' for n, l in sorted(names, key=lambda t: t[1]))[:170]
    group = lambda m: MODULES[m].rsplit('.', 1)[0]
    print('--- from what stays to what moves (points the wrong way when the first is GHOST)')
    for (a, b), names in sorted(edges.items()):
        if b in MODULES and a not in MODULES: print(f'{a} -> {b}: {say(names)}')
    print('--- between the groups that move')
    for (a, b), names in sorted(edges.items()):
        if a in MODULES and b in MODULES and group(a) != group(b): print(f'{group(a)}: {a.split(".")[-1]} -> {group(b)}: {b.split(".")[-1]}: {say(names)}')
    print('--- what the moving files need from GHOST')
    need = collections.defaultdict(set)
    for (a, b), names in edges.items():
        if a in MODULES and b not in MODULES and b.startswith('ghost_backend'): need[b].add(MODULES[a].replace('GRIM_Backend.', ''))
    for b, who in sorted(need.items()): print(f'{b}: {", ".join(sorted(who))}')
