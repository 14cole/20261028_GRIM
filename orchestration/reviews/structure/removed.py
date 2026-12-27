"""Which functions, classes and methods a change took out of files that are still there: removed.py BEFORE AFTER OUT.md (commits)"""
import ast
import subprocess
import sys

before, after, out = sys.argv[1:4]


def git(*words):
    return subprocess.run(['git', *words], capture_output=True, check=True).stdout.decode('utf-8')


def definitions(commit, path):
    """{full name: lines}, without what is defined inside a function."""
    found = {}

    def walk(nodes, prefix):
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                first = min([node.lineno] + [d.lineno for d in node.decorator_list])
                found[prefix + node.name] = node.end_lineno - first + 1
                if isinstance(node, ast.ClassDef):
                    walk(node.body, f'{prefix}{node.name}.')
            elif isinstance(node, (ast.If, ast.Try)):
                walk(node.body + node.orelse, prefix)
    walk(ast.parse(git('show', f'{commit}:{path}')).body, '')
    return found


rows = []
for path in git('diff', '--name-only', '--diff-filter=M', before, after, '--', '*.py').splitlines():
    old, new = definitions(before, path), definitions(after, path)
    gone = {name: lines for name, lines in old.items() if name not in new}
    whole = {name: lines for name, lines in gone.items() if not any(name.startswith(other + '.') for other in gone)}     # not the methods of a class that is gone
    if whole:
        rows.append((sum(whole.values()), path, whole))
rows.sort(key=lambda row: -row[0])
deleted = [path for path in git('diff', '--name-only', '--diff-filter=D', before, after).splitlines()]
count, lines = sum(len(whole) for *_, whole in rows), sum(size for size, *_ in rows)
text = ['# What UPD-121 took out', '', f'{count} functions, classes and methods with {lines:,} lines, which no part of the program, no test and no study named, and {len(deleted)} whole files, some of which held only such code.',
        f'Each of them is still in the git history: `git show {before[:8]}:FILE`.', '', '| File | Lines | Definitions (lines) |', '|---|---:|---|']
text += [f'| `{path}` | {size} | ' + ', '.join(f'`{name}` {n}' for name, n in whole.items()) + ' |' for size, path, whole in rows]
folders = {}
for path in deleted:
    key = path if 'studies/fmm_backend' not in path else 'tools/GHOST/studies/fmm_backend/'
    folders[key] = folders.get(key, 0) + 1
text += ['', '## Whole files', ''] + [f'- `{path}`' + (f', {n} files' if n > 1 else '') for path, n in folders.items()]
open(out, 'w', encoding='utf-8').write('\n'.join(text) + '\n')
print(count, 'definitions,', lines, 'lines,', len(deleted), 'files')
