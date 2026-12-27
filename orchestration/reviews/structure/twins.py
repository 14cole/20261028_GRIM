"""Functions that stand more than once: the same code with other names, and nearly the same code.
twins.py CHECKOUT OUT.json [least lines]"""
import ast, collections, hashlib, io, json, pathlib, subprocess, sys, tokenize, keyword
top = pathlib.Path(sys.argv[1]); least = int(sys.argv[3]) if len(sys.argv) > 3 else 5
files = [n for n in subprocess.run(['git', '-C', str(top), 'ls-files', '*.py'], capture_output=True, text=True).stdout.split('\n') if n and '/tests/' not in n and '/studies/' not in n]
funcs = []
class Plain(ast.NodeTransformer):
    """Local names by their order, no docstring, no annotations."""
    def __init__(s, local): s.local = local; s.number = {}
    def name(s, n): return f'v{s.number.setdefault(n, len(s.number))}' if n in s.local else n
    def visit_Name(s, node): return ast.Name(id=s.name(node.id), ctx=ast.Load())
    def visit_arg(s, node): return ast.arg(arg=s.name(node.arg), annotation=None)
    def visit_FunctionDef(s, node):
        body = node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str): body = body[1:]
        args = s.visit(node.args); return ast.FunctionDef(name='f', args=args, body=[s.visit(b) for b in body] or [ast.Pass()], decorator_list=[], returns=None, type_params=[])
    def visit_AnnAssign(s, node):
        s.generic_visit(node); return ast.Assign(targets=[node.target], value=node.value) if node.value else ast.Pass()
def locals_of(node):
    names = {a.arg for a in ast.walk(node.args) if isinstance(a, ast.arg)}
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store): names.add(n.id)
        elif isinstance(n, ast.arg): names.add(n.arg)
    return names
for f in files:
    text = (top / f).read_text(encoding='utf-8'); tree = ast.parse(text); lines = text.splitlines()
    def go(node, owner):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                n = c.end_lineno - c.lineno + 1
                body = [b for b in c.body if not (isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant))]
                code = sum(b.end_lineno - b.lineno + 1 for b in body)
                if code >= least:
                    plain = ast.dump(Plain(locals_of(c)).visit(ast.parse(ast.unparse(c)).body[0]))
                    bare = ast.unparse(ast.fix_missing_locations(ast.FunctionDef(name='f', args=c.args, body=body or c.body, decorator_list=[], returns=None, type_params=[], lineno=1, col_offset=0)))
                    named = [k.string for k in tokenize.generate_tokens(io.StringIO(bare).readline) if k.type in (tokenize.NAME, tokenize.STRING, tokenize.NUMBER, tokenize.OP)]
                    funcs.append(dict(file=f, name=(owner + '.' if owner else '') + c.name, line=c.lineno, lines=code, key=hashlib.sha1(plain.encode()).hexdigest(), named=named))
                go(c, owner)
            elif isinstance(c, ast.ClassDef): go(c, (owner + '.' if owner else '') + c.name)
            else: go(c, owner)
    go(tree, '')
same = collections.defaultdict(list)
for x in funcs: same[x['key']].append(x)
groups = [g for g in same.values() if len(g) > 1]
print(len(funcs), 'functions of', least, 'lines and more;', len(groups), 'groups with the same code;', sum(sum(x['lines'] for x in g[1:]) for g in groups), 'lines could go')
# nearly the same: many equal runs of 8 tokens with their names
K = 8; runs = collections.defaultdict(set); sets = []
for i, x in enumerate(funcs):
    t = x['named']; s = {hash(tuple(t[j:j + K])) for j in range(max(0, len(t) - K + 1))}; sets.append(s)
    for h in s: runs[h].add(i)
pairs = collections.Counter()
for h, who in runs.items():
    if 1 < len(who) <= 12:
        w = sorted(who)
        for a in range(len(w)):
            for b in range(a + 1, len(w)): pairs[w[a], w[b]] += 1
near = []
for (a, b), n in pairs.items():
    if funcs[a]['key'] == funcs[b]['key'] or funcs[a]['lines'] < 8 or funcs[b]['lines'] < 8: continue
    share = n / min(len(sets[a]), len(sets[b])); both = n / len(sets[a] | sets[b])
    if both > 0.5: near.append((both, share, a, b))
near.sort(key=lambda r: -min(funcs[r[2]]['lines'], funcs[r[3]]['lines']))
def short(n): return n.replace('tools/GHOST/ghost_backend/', 'G/').replace('GRIM_Backend/', 'R/').replace('tools/GHOST/', 'T/').replace('tools/FREDDY/', 'F/')
json.dump({'same': [[(x['file'], x['name'], x['line'], x['lines']) for x in g] for g in groups], 'near': [(round(p, 2), [(funcs[i]['file'], funcs[i]['name'], funcs[i]['line'], funcs[i]['lines']) for i in (a, b)]) for p, _, a, b in near]}, open(sys.argv[2], 'w'))
print('--- the same code'); 
for g in sorted(groups, key=lambda g: -sum(x['lines'] for x in g[1:])): print(f"{g[0]['lines']:4} x{len(g)}", ' | '.join(f"{short(x['file'])}:{x['name']}" for x in g))
print('--- nearly the same:', len(near), 'pairs')
for p, share, a, b in near[:120]: print(f"{p:.2f} {funcs[a]['lines']:4}/{funcs[b]['lines']:<4} {short(funcs[a]['file'])}:{funcs[a]['name']} | {short(funcs[b]['file'])}:{funcs[b]['name']}")
