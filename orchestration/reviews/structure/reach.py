"""What no entry point can reach, by names. A name used anywhere in living code keeps everything of that name alive,
so what is listed is dead for sure as far as names in the source go; what shares a name with living code is not listed.
reach.py CHECKOUT OUT.json [--no-qt]"""
import ast, collections, json, pathlib, re, subprocess, sys
top = pathlib.Path(sys.argv[1]).resolve()
listed = [n for n in subprocess.run(['git', '-C', str(top), 'ls-files', '*.py'], capture_output=True, text=True).stdout.split('\n') if n]
tests = [n for n in listed if '/tests/' in n]; studies = [n for n in listed if '/studies/' in n]
product = [n for n in listed if n not in set(tests) | set(studies)]
word = re.compile(r'[A-Za-z_][A-Za-z_0-9]*')
class Unit:
    def __init__(s, file, name, kind, node, owner=None):
        s.file, s.name, s.kind, s.owner, s.line, s.end = file, name, kind, owner, getattr(node, 'lineno', 1), getattr(node, 'end_lineno', 1)
        if getattr(node, 'decorator_list', None): s.line = min([s.line] + [d.lineno for d in node.decorator_list])
        s.uses = set(); s.bases = []; s.decorators = []
def uses(nodes, alias):
    found = set()
    for top_node in nodes:
        for node in ast.walk(top_node):
            if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store): found.add(node.id); found.add(alias.get(node.id, node.id))
            elif isinstance(node, ast.Attribute) and not isinstance(node.ctx, ast.Store): found.add(node.attr)
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) < 200: found.update(word.findall(node.value))
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                pass
    return found
def docless(body):
    return body[1:] if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str) else body
units = []; modules = {}
def take(file):
    tree = ast.parse((top / file).read_text(encoding='utf-8')); alias = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for a in node.names:
                if a.asname: alias[a.asname] = a.name
    m = Unit(file, '<module>', 'module', tree); loose = []
    def walk_body(body, owner):
        """The statements that run when the module is read; definitions become units of their own."""
        for node in docless(body):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                u = Unit(file, node.name, 'method' if owner else 'function', node, owner)
                u.uses = uses(docless(node.body) + [node.args] + ([node.returns] if node.returns else []), alias)
                u.decorators = [ast.unparse(d) for d in node.decorator_list]; units.append(u)
                (owner or m).uses |= uses(node.decorator_list, alias)
            elif isinstance(node, ast.ClassDef):
                c = Unit(file, node.name, 'class', node, owner); units.append(c)
                c.bases = [ast.unparse(b).split('.')[-1] for b in node.bases]
                c.uses |= uses(node.bases + node.keywords + node.decorator_list, alias)
                walk_body(node.body, c)
            elif isinstance(node, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
                for part in ('body', 'orelse', 'finalbody'):
                    if getattr(node, part, None): walk_body(getattr(node, part), owner)
                for h in getattr(node, 'handlers', []): walk_body(h.body, owner)
                extra = [getattr(node, k) for k in ('test', 'iter') if getattr(node, k, None)] + [i.context_expr for i in getattr(node, 'items', [])]
                (owner or m).uses |= uses(extra, alias)
            else: (owner or m).uses |= uses([node], alias)
    walk_body(tree.body, None); modules[file] = m; return m
for f in product: take(f)
extra = set()
if '--with-tests' in sys.argv:
    for f in tests + studies:                                             # what tests and studies name counts as used
        extra |= set(word.findall((top / f).read_text(encoding='utf-8')))
qt = set()
try:
    from PySide6 import QtCore, QtGui, QtWidgets
    for lib in (QtCore, QtGui, QtWidgets):
        for k in dir(lib):
            v = getattr(lib, k)
            if isinstance(v, type): qt.update(dir(v))
except Exception as e: print('no Qt here', e)
import threading, json as _j, argparse, logging, http.server, io, collections.abc
for v in (threading.Thread, _j.JSONEncoder, argparse.ArgumentParser, argparse.Action, argparse.HelpFormatter, logging.Handler, io.IOBase, collections.abc.Mapping): qt.update(dir(v))
qt |= {'do_3d_projection','tick_values','make_image','press_pan','press_zoom','_matvec','_rmatvec','_matmat','listWidget','isSelected','switch_backend','get_original_num_threads'}
named = collections.defaultdict(list)
for u in units: named[u.name].append(u)
classes = {u.name: u for u in units if u.kind == 'class'}
def close(start):
    """Everything reached from the names in `start`."""
    names = set(start); live = set(); changed = True
    while changed:
        changed = False
        for u in units:
            if id(u) in live: continue
            if u.owner is not None and id(u.owner) not in live: continue
            special = u.kind == 'method' and ((u.name.startswith('__') and u.name.endswith('__')) or u.name in qt and u.owner.bases or any(b in classes and any(x.owner is classes[b] and x.name == u.name for x in named[u.name]) for b in u.owner.bases) and u.name in names)
            if u.name in names or special:
                live.add(id(u)); before = len(names); names |= u.uses; changed = True
    return names, live
start = set(extra)
for f, m in modules.items(): start |= m.uses
start |= {'__getattr__'}
names, live = close(start)
dead = [u for u in units if id(u) not in live and (u.owner is None or id(u.owner) in live)]
# what tests and studies name
def named_in(files):
    out = collections.defaultdict(set)
    for f in files:
        for w in set(word.findall((top / f).read_text(encoding='utf-8'))): out[w].add(f)
    return out
in_tests, in_studies = named_in(tests), named_in(studies)
other = collections.defaultdict(set)
for n in subprocess.run(['git', '-C', str(top), 'ls-files'], capture_output=True, text=True).stdout.split('\n'):
    if n and not n.endswith('.py'):
        try: t = (top / n).read_text(encoding='utf-8')
        except Exception: continue
        for w in set(word.findall(t)): other[w].add(n)
rows = [dict(file=u.file, name=u.name, owner=u.owner.name if u.owner else None, kind=u.kind, line=u.line, end=u.end, lines=u.end - u.line + 1,
             tests=sorted(in_tests[u.name]), studies=sorted(in_studies[u.name]), other=sorted(other[u.name])) for u in dead]
json.dump(rows, open(sys.argv[2], 'w'), indent=0)
print('with tests' if extra else 'product only', len(product), 'product files,', len(units), 'definitions,', len(dead), 'not reached;', sum(r['lines'] for r in rows), 'lines')
