"""Imports that their own file does not use: does anybody fetch the name from there? passed_on.py CHECKOUT RUFF.txt"""
import ast, collections, pathlib, re, subprocess, sys
top = pathlib.Path(sys.argv[1]).resolve()
files = [n for n in subprocess.run(['git', '-C', str(top), 'ls-files', '*.py'], capture_output=True, text=True).stdout.split('\n') if n]
def module(n):
    p = n[:-3].split('/')
    if p[0] == 'tools' and p[1] in ('GHOST', 'FREDDY'): p = p[2:]
    return '.'.join(p[:-1] if p[-1] == '__init__' else p)
where = {module(n): n for n in files}; asked = collections.defaultdict(set)
for n in files:
    text = (top / n).read_text(encoding='utf-8'); tree = ast.parse(text); me = module(n); package = me if n.endswith('__init__.py') else me.rpartition('.')[0]; bound = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            base = node.module or ''
            if node.level: base = '.'.join(package.split('.')[:len(package.split('.')) - node.level + 1] + ([node.module] if node.module else []))
            for a in node.names:
                if base in where: asked[where[base]].add(a.name)
                if base + '.' + a.name in where: bound[a.asname or a.name] = where[base + '.' + a.name]
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.name in where: bound[a.asname or a.name] = where[a.name]
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            root = ast.unparse(node.value) if isinstance(node.value, (ast.Name, ast.Attribute)) else ''
            if root in bound: asked[bound[root]].add(node.attr)
            else: asked['?'].add(node.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            for w in re.findall(r'\w+', node.value[:300]): asked['text'].add(w)
rows = collections.defaultdict(list); total = kept = 0
for l in open(sys.argv[2]):
    m = re.match(r'(\S+?):(\d+):\d+: F401 .*?`(.+?)` imported but unused', l)
    if not m or '/tests/' in m[1] or '/studies/' in m[1]: continue
    name = m[3].split(' as ')[-1].split('.')[-1]; total += 1
    if name in asked[m[1]]: kept += 1; continue
    rows[m[1]].append((name, name in asked['text'] and '"' or '', name in asked['?'] and '?' or ''))
print(total, 'imports unused in their file;', kept, 'fetched from there by others;', sum(map(len, rows.values())), 'by nobody')
def short(n): return n.replace('tools/GHOST/ghost_backend/', 'G/').replace('GRIM_Backend/', 'R/').replace('tools/GHOST/', 'T/').replace('tools/FREDDY/', 'F/')
for f, r in sorted(rows.items(), key=lambda t: -len(t[1]))[:25]: print(f'{len(r):4} {short(f):42}', ' '.join(a + b + c for a, b, c in r)[:170])
