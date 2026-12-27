"""Take definitions out of a checkout. prune.py CHECKOUT LIST.json KEEP.txt [--dry]
LIST: rows of reach.py. KEEP: lines `file name-or-*` that stay. Line ends stay as they are."""
import ast, collections, json, pathlib, sys
top = pathlib.Path(sys.argv[1]); rows = json.load(open(sys.argv[2])); keep = [l.split() for l in open(sys.argv[3]) if l.strip() and not l.startswith('#')]
def kept(r):
    full = (r['owner'] + '.' if r['owner'] else '') + r['name']
    return any(r['file'] == f and (n == '*' or n == full or full.startswith(n + '.')) for f, n in keep)
by = collections.defaultdict(list)
for r in rows:
    if not kept(r): by[r['file']].append(r)
total = count = 0
for f, rs in sorted(by.items()):
    p = top / f; raw = p.read_bytes(); text = raw.decode('utf-8'); lines = text.splitlines(keepends=True); tree = ast.parse(text); drop = set()
    parents = {}
    for node in ast.walk(tree):
        for c in ast.iter_child_nodes(node): parents[c] = node
    want = {(r['name'], r['line'], r['end']) for r in rs}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            a = min([node.lineno] + [d.lineno for d in node.decorator_list])
            if (node.name, a, node.end_lineno) not in want: continue
            b = node.end_lineno; indent = lines[node.lineno - 1][:len(lines[node.lineno - 1]) - len(lines[node.lineno - 1].lstrip())]
            while a > 1 and lines[a - 2].startswith(indent + '#') : a -= 1
            while b < len(lines) and not lines[b].strip(): b += 1
            drop |= set(range(a, b + 1)); count += 1
    if len(drop) == 0: print('nothing found in', f); continue
    new = [l for i, l in enumerate(lines, 1) if i not in drop]
    out = ''.join(new)
    while out.endswith(('\n\n', '\r\n\r\n')): out = out[:-2] if out.endswith('\r\n') else out[:-1]
    try: ast.parse(out)
    except SyntaxError as e: print('does not parse:', f, e); continue
    total += len(drop)
    if '--dry' not in sys.argv: p.write_bytes(out.encode('utf-8'))
print(count, 'definitions,', total, 'lines with their comments and blank lines, in', len(by), 'files')
