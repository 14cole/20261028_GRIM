"""What a removal leaves behind: module constants and class attributes that nobody names now, and texts that still name what is gone.
left_behind.py BEFORE_CHECKOUT AFTER_CHECKOUT"""
import ast, collections, pathlib, re, subprocess, sys
word = re.compile(r'[A-Za-z_][A-Za-z_0-9]*')
def texts(top):
    top = pathlib.Path(top); out = {}
    for n in subprocess.run(['git', '-C', str(top), 'ls-files'], capture_output=True, text=True).stdout.split('\n'):
        if n and (top / n).is_file() and n.rsplit('.', 1)[-1] in ('py', 'md', 'c', 'h', 'json', 'yml', 'toml', 'bat', 'txt', 'sh', 'ps1'):
            try: out[n] = (top / n).read_text(encoding='utf-8')
            except UnicodeDecodeError: pass
    return out
def counts(files):
    c = collections.Counter()
    for t in files.values(): c.update(word.findall(t))
    return c
def defined(files):
    """{(file, name)} of functions, classes and methods; {(file, owner, name): line} of plain names given a value in a module or class body."""
    defs, plain = set(), {}
    for n, t in files.items():
        if not n.endswith('.py'): continue
        def body(nodes, owner):
            for node in nodes:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): defs.add((n, node.name))
                elif isinstance(node, ast.ClassDef): defs.add((n, node.name)); body(node.body, node.name)
                elif isinstance(node, (ast.If, ast.Try)):
                    for part in ('body', 'orelse', 'finalbody'): body(getattr(node, part, []), owner)
                    for h in getattr(node, 'handlers', []): body(h.body, owner)
                elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                    for target in getattr(node, 'targets', None) or [node.target]:
                        for name in ast.walk(target):
                            if isinstance(name, ast.Name): plain[n, owner, name.id] = node.lineno
        body(ast.parse(t).body, None)
    return defs, plain
def read(files):
    """How often each name is read, imported or named in a short string; and where `self.name` is given a value."""
    c, own = collections.Counter(), {}
    for n, t in files.items():
        if not n.endswith('.py'): continue
        for node in ast.walk(ast.parse(t)):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load): c[node.id] += 1
            elif isinstance(node, ast.Attribute):
                if isinstance(node.ctx, ast.Load): c[node.attr] += 1
                elif isinstance(node.value, ast.Name) and node.value.id == 'self': own.setdefault((n, 'self', node.attr), node.lineno)
            elif isinstance(node, (ast.Import, ast.ImportFrom)): c.update(x.name for x in node.names)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) < 200: c.update(word.findall(node.value))
    return c, own
before, after = texts(sys.argv[1]), texts(sys.argv[2])
(db, pb), (da, pa) = defined(before), defined(after); (b, _), (a, own) = read(before), read(after)
print('--- names given a value that nobody reads now')
for (n, owner, name), line in sorted({**own, **pa}.items(), key=lambda t: (t[0][0], t[1])):
    if not a[name] and b[name]: print(f'{n}:{line} {owner + "." if owner else ""}{name}')
print('--- texts that name what is gone')
gone = {name for n, name in db if '/studies/' not in n and '/tests/' not in n} - {name for _n, name in da} - {name for *_k, name in pa}
gone = {name for name in gone if len(name) > 7 or '_' in name.strip('_')}      # shorter ones are ordinary words
for n, t in sorted(after.items()):
    for i, l in enumerate(t.splitlines(), 1):
        hit = sorted(gone & set(word.findall(l)))
        if hit: print(f'{n}:{i} {hit} {l.strip()[:150]}')
