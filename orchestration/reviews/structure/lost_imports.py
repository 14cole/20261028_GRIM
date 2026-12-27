"""Imports of names that a module of this checkout no longer has. lost_imports.py CHECKOUT [--fix]"""
import ast, pathlib, subprocess, sys, re
top = pathlib.Path(sys.argv[1]).resolve(); fix = '--fix' in sys.argv
files = [n for n in subprocess.run(['git', '-C', str(top), 'ls-files', '*.py'], capture_output=True, text=True).stdout.split('\n') if n and (top / n).exists()]
files = [n for n in files if '/studies/' not in n]
def module(n):
    p = n[:-3].split('/')
    if p[0] == 'tools' and p[1] in ('GHOST', 'FREDDY'): p = p[2:]
    return '.'.join(p[:-1] if p[-1] == '__init__' else p)
where = {module(n): n for n in files}
def has(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): names.add(node.name)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store): names.add(node.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)): names |= {(a.asname or a.name).split('.')[0] for a in node.names}
    return names
again = True; total = 0
while again:
    again = False
    trees = {n: ast.parse((top / n).read_bytes().decode('utf-8')) for n in files}; own = {n: has(t) for n, t in trees.items()}
    for n, tree in trees.items():
        me = module(n); package = me if n.endswith('__init__.py') else me.rpartition('.')[0]; todo = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.ImportFrom): continue
            base = node.module or ''
            if node.level:
                up = package.split('.')[:len(package.split('.')) - node.level + 1]; base = '.'.join(up + ([node.module] if node.module else []))
            if base not in where or '__getattr__' in own[where[base]]: continue
            gone = [a for a in node.names if a.name != '*' and a.name not in own[where[base]] and base + '.' + a.name not in where]
            if gone: todo.append((node, gone, base))
        if not todo: continue
        text = (top / n).read_bytes().decode('utf-8'); eol = '\r\n' if '\r\n' in text else '\n'; lines = text.split(eol)
        used = {x.id for x in ast.walk(tree) if isinstance(x, ast.Name)}
        for node, gone, base in sorted(todo, key=lambda t: -t[0].lineno):
            print(n, node.lineno, base, [a.name for a in gone], 'USED THERE' if any((a.asname or a.name) in used for a in gone) else '')
            if not fix: continue
            left = [a for a in node.names if a not in gone]; ind = lines[node.lineno - 1][:node.col_offset]
            if not left: repl = [] if node in tree.body else [ind + 'pass']
            elif node.lineno == node.end_lineno: repl = [ind + ast.unparse(ast.ImportFrom(module=node.module, names=left, level=node.level))]
            else:
                block = lines[node.lineno - 1:node.end_lineno]
                for a in sorted(gone, key=lambda a: (-a.lineno, -a.col_offset)):
                    i = a.lineno - node.lineno; l = block[i]; block[i] = l[:a.col_offset] + re.sub(r'^\s*,\s?', '', l[a.end_col_offset:])
                    if not block[i].strip(): del block[i]
                repl = block
            lines[node.lineno - 1:node.end_lineno] = repl; total += len(gone); again = True
        if fix:
            out = eol.join(lines); ast.parse(out); (top / n).write_bytes(out.encode('utf-8'))
    if not fix: break
print(total, 'taken out')
