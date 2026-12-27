"""Moves the calculations and tests of the PO Solver and Assembly tabs out of GHOST's folder into GRIM_Backend.

move.py CHECKOUT      (a clean checkout; nothing is committed)

Files keep their names and their line ends. Every text that is replaced must be there exactly as often as said.
"""
import ast, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from move_table import BACKEND, FILES, MODULES

top = Path(sys.argv[1]).resolve()
git = lambda *words: subprocess.run(['git', '-C', str(top), *words], check=True, capture_output=True, text=True).stdout
assert not git('status', '--porcelain'), 'the checkout has changes'
TEMPLATES = {f'{BACKEND}geometry/templates/{name}_features_template.csv':
             f'GRIM_Backend/assembly/calculation/templates/{name}_features_template.csv' for name in ('line', 'point')}


# ---- reading and writing with the line ends of each file ----------------------------------------------------------

def read(path):
    raw = (top / path).read_bytes()
    crlf = raw.count(b'\r\n')
    assert crlf in (0, raw.count(b'\n')), f'{path} has mixed line ends'
    return raw.decode('utf-8').replace('\r\n', '\n'), bool(crlf)


def write(path, text, crlf=False):
    if path.endswith('.py'):
        compile(text, path, 'exec')
    (top / path).parent.mkdir(parents=True, exist_ok=True)
    (top / path).write_bytes((text.replace('\n', '\r\n') if crlf else text).encode('utf-8'))


def swap(path, *pairs):
    """Replace (old, new) or (old, new, how often)."""
    text, crlf = read(path)
    for old, new, *often in pairs:
        often = often[0] if often else 1
        assert text.count(old) == often, f'{path}: {text.count(old)} times instead of {often}: {old[:90]!r}'
        text = text.replace(old, new)
    write(path, text, crlf)


# ---- import statements --------------------------------------------------------------------------------------------

NAMED = re.compile(r'\b(' + '|'.join(re.escape(name) for name in sorted(MODULES, key=len, reverse=True)) + r')\b(?!\.py)')
PACKAGES = {name.rsplit('.', 1)[0] for name in MODULES}


def statement(module, names, indent=''):
    """An import statement, over several lines when it is long."""
    line = f'{indent}from {module} import {", ".join(names)}'
    if len(line) <= 110:
        return line
    lines, now = [], f'{indent}   '
    for name in names:
        if len(now) + len(name) + 2 > 106:
            lines.append(now)
            now = f'{indent}   '
        now += f' {name},'
    return '\n'.join([f'{indent}from {module} import (', *lines, now, f'{indent})'])


def split_packages(text):
    """``from ghost_backend.assembly import fields, workflow`` becomes one statement for each place."""
    lines = text.split('\n')
    found = [node for node in ast.walk(ast.parse(text)) if isinstance(node, ast.ImportFrom) and node.module in PACKAGES]
    for node in sorted(found, key=lambda each: -each.lineno):
        places = {}
        for item in node.names:
            moved = MODULES.get(f'{node.module}.{item.name}')
            written = item.name + (f' as {item.asname}' if item.asname else '')
            places.setdefault(moved.rsplit('.', 1)[0] if moved else node.module, []).append(written)
        lines[node.lineno - 1:node.end_lineno] = '\n'.join(
            statement(module, names, ' ' * node.col_offset) for module, names in sorted(places.items())).split('\n')
    return '\n'.join(lines)


def tidy_blocks(text):
    """Imports of GRIM and GHOST that follow each other stand in order, GRIM's first: those find GHOST."""
    lines, tree = text.split('\n'), ast.parse(text)
    ours = lambda node: isinstance(node, ast.ImportFrom) and not node.level and (node.module or '').split('.')[0] in ('GRIM_Backend', 'ghost_backend')
    for holder in [tree, *(node for node in ast.walk(tree) if isinstance(getattr(node, 'body', None), list) and node is not tree)]:
        run = []
        for node in [*holder.body, None]:
            if node is not None and ours(node) and (not run or node.lineno == run[-1].end_lineno + 1):
                run.append(node)
                continue
            if len(run) > 1:
                texts = []
                for each in run:
                    names = [item.name + (f' as {item.asname}' if item.asname else '') for item in each.names]
                    kept = '\n'.join(lines[each.lineno - 1:each.end_lineno])
                    if len(kept.split('\n')[0]) > 110 or (each.lineno == each.end_lineno and len(kept) > 110):
                        kept = statement(each.module, names, ' ' * each.col_offset)
                    texts.append(((each.module, names[0]), kept))
                new = [kept for _key, kept in sorted(texts, key=lambda pair: pair[0])]
                joined = '\n'.join(new).split('\n')
                if len(joined) != run[-1].end_lineno - run[0].lineno + 1:
                    joined_block = joined
                    lines[run[0].lineno - 1:run[-1].end_lineno] = joined_block
                    return tidy_blocks('\n'.join(lines))
                lines[run[0].lineno - 1:run[-1].end_lineno] = joined
            run = [node] if node is not None and ours(node) else []
    return '\n'.join(lines)


def renamed(text):
    text = split_packages(text)
    return NAMED.sub(lambda match: MODULES[match[1]], text)


# ---- 1. the files -------------------------------------------------------------------------------------------------

for old, new in {**FILES, **TEMPLATES}.items():
    (top / new).parent.mkdir(parents=True, exist_ok=True)
    git('mv', old, new)
for path in FILES.values():
    text, crlf = read(path)
    text = renamed(text)
    if '/tests/' in path:
        text = text.replace('from tests import ', 'from GRIM_Backend.tests import ').replace('from tests.', 'from GRIM_Backend.tests.')
    write(path, tidy_blocks(text), crlf)

ABOUT = {
    'GRIM_Backend/geometry':
        "Surface meshes for the PO Solver and Assembly: their files, quality, which side is out, and axes.",
    'GRIM_Backend/po/calculation':
        "What the PO Solver tab calculates: a body's response from its surface mesh.",
    'GRIM_Backend/assembly/calculation':
        'What the Assembly tab calculates: placing parts on a body, checking them, and building the vehicle.',
}
for package, words in ABOUT.items():
    write(f'{package}/__init__.py', f'''"""{words}"""
from GRIM_Backend.integrations.ghost import require_ghost

require_ghost()     # the modules here import from ghost_backend
''')

exec(compile((Path(__file__).resolve().parent / 'move_edits.py').read_text(encoding='utf-8'), 'move_edits.py', 'exec'))
git('add', '-A', '-f', 'GRIM_Backend/tests')
git('add', '-A')
print(git('diff', '--cached', '--stat', '-M', 'HEAD')[-1500:])
