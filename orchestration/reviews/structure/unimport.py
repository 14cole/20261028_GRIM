"""Take single imported names out. unimport.py CHECKOUT BEFORE.txt AFTER.txt (ruff, concise): only what became unused."""
import ast, collections, pathlib, re, sys
top = pathlib.Path(sys.argv[1])
def read(n):
    c = collections.Counter()
    for l in open(n):
        m = re.match(r'(\S+?):\d+:\d+: (F401) .*?`(.+?)` imported but unused', l)
        if m: c[(m[1], m[3])] += 1
    return c
new = read(sys.argv[3]) - read(sys.argv[2]); by = collections.defaultdict(set)
for (f, dotted) in new: by[f].add(dotted)
done = 0
for f, names in sorted(by.items()):
    p = top / f; text = p.read_bytes().decode('utf-8'); eol = '\r\n' if '\r\n' in text else '\n'; lines = text.split(eol); tree = ast.parse(text)
    body_of = {}
    for node in ast.walk(tree):
        for part in ('body', 'orelse', 'finalbody'):
            for c in (getattr(node, part, None) if isinstance(getattr(node, part, None), list) else []):
                if isinstance(c, ast.stmt): body_of[c] = getattr(node, part)
    for node in sorted((n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))), key=lambda n: -n.lineno):
        base = ('.' * node.level + (node.module or '') + '.') if isinstance(node, ast.ImportFrom) else ''
        gone = [a for a in node.names if base + a.name in names or (isinstance(node, ast.ImportFrom) and node.level and base.replace('..', '.') + a.name in names)]
        if not gone: continue
        left = [a for a in node.names if a not in gone]; ind = lines[node.lineno - 1][:node.col_offset]
        tail = re.search(r'(\s+#.*)$', lines[node.end_lineno - 1]) if node.end_lineno == node.lineno else None
        if not left: repl = [] if len(body_of[node]) > 1 or isinstance(tree, ast.Module) and node in tree.body else [ind + 'pass']
        elif node.lineno == node.end_lineno:
            repl = [ind + ast.unparse(ast.ImportFrom(module=node.module, names=left, level=node.level) if isinstance(node, ast.ImportFrom) else ast.Import(names=left)) + (tail[1] if tail else '')]
        else:
            block = lines[node.lineno - 1:node.end_lineno]
            for a in sorted(gone, key=lambda a: (-a.lineno, -a.col_offset)):
                i = a.lineno - node.lineno; l = block[i]; before, after = l[:a.col_offset], l[a.end_col_offset:]
                after = re.sub(r'^\s*,\s?', '', after); block[i] = before + after
                if not block[i].strip(): del block[i]
            repl = block
        lines[node.lineno - 1:node.end_lineno] = repl; done += len(gone)
    out = eol.join(lines)
    try: ast.parse(out)
    except SyntaxError as e: print('does not parse', f, e); continue
    p.write_bytes(out.encode('utf-8'))
print(done, 'names out of', sum(map(len, by.values())), 'in', len(by), 'files')
