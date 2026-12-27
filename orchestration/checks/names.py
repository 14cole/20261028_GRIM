"""Does every name that GRIM's code takes from its own modules exist? names.py CHECKOUT   (needs PySide6; about 15 s)

Imports inside functions and uses such as module.name only fail when their line runs, so a test can miss them after code was moved or removed.
"""
import ast
import importlib
import importlib.util
import os
import sys
import types
import warnings
from pathlib import Path

warnings.simplefilter('ignore')
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('MPLBACKEND', 'Agg')
top = Path(sys.argv[1]).resolve()
OWN = ('GRIM_Backend', 'ghost_backend', 'tools', 'ibc', 'freddy')
sys.path[:0] = [str(top), str(top / 'tools/GHOST'), str(top / 'tools/FREDDY')]
from PySide6.QtWidgets import QApplication

app, imports, inside, uses, wrong = QApplication([]), 0, 0, 0, []


def taken(module, name=None):
    """The thing that this import binds; raises if there is none."""
    found = importlib.import_module(module)
    if name in (None, '*'):
        return found
    return getattr(found, name) if hasattr(found, name) else importlib.import_module(f'{module}.{name}')


for path in sorted([*top.glob('GRIM_Backend/**/*.py'), *top.glob('tools/**/*.py'), *top.glob('*.py')]):
    tree, file = ast.parse(path.read_text(encoding='utf-8-sig')), str(path.relative_to(top))
    parts = list(path.relative_to(top).with_suffix('').parts)
    package = '.'.join((parts[2:] if parts[0] == 'tools' else parts)[:-1])
    lazy = {child for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) for child in ast.walk(node)}
    bound, local = {}, {node.arg for node in ast.walk(tree) if isinstance(node, ast.arg)} | {
        node.id for node in ast.walk(tree) if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            module = importlib.util.resolve_name('.' * node.level + (node.module or ''), package) if node.level else node.module
            wanted = [(module, alias.name, alias.asname or alias.name) for alias in node.names]
        elif isinstance(node, ast.Import):
            wanted = [(alias.name, None, alias.asname) for alias in node.names]
        else:
            continue
        for module, name, here in wanted:
            if module.split('.')[0] not in OWN:
                continue
            imports, inside = imports + 1, inside + (node in lazy)
            try:
                thing = taken(module, name)
            except Exception as error:
                wrong.append(f'{file}:{node.lineno} {module} {name or ""}: {type(error).__name__}: {error}')
                continue
            if here and isinstance(thing, types.ModuleType):
                bound.setdefault(here, []).append(thing)
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in bound and node.value.id not in local:
            uses += 1
            if isinstance(node.ctx, ast.Load) and not any(hasattr(module, node.attr) for module in bound[node.value.id]):
                wrong.append(f'{file}:{node.lineno} {node.value.id}.{node.attr}: the module does not have it')
print(f'{imports} imports of own modules, {inside} of them inside functions, and {uses} uses through a module; {len(wrong)} wrong')
print('\n'.join(wrong), end='\n' * bool(wrong), flush=True)
os._exit(bool(wrong))
