#!/usr/bin/env python3
"""Find problems an update adds that need no running of it.

    python static.py BASE_CHECKOUT CANDIDATE_CHECKOUT

Only what the candidate adds is listed. Lines marked BAD make the exit status 1.
Lines marked LOOK need a person to read them. Needs git and pyflakes.
"""
import ast
import builtins
import collections
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

# Import roots, as the application sets them.
ROOTS = ('.', 'tools/GHOST', 'tools/FREDDY')
PROTECTED = re.compile(r'requirements.*\.txt$|^\.github/|\.(dll|so|pyd|exe|bat|ps1|cmd)$|build_distribution\.py$|^\.gitignore$')
PRIVATE = re.compile(r'(/home/(?!user\b|runner\b)\w+|/Users/\w+|[A-Za-z]:\\+Users\\+(?!Public|<)\w+'
                     r'|\b(ghp|gho|ghs|github_pat|sk-ant|sk|AKIA|xox[bp])[-_][A-Za-z0-9]{16,}|BEGIN [A-Z ]*PRIVATE KEY'
                     r'|[\w.+-]+@(?!example\.|anthropic\.com|users\.noreply)[\w-]+\.(com|org|net|edu|mil|gov)\b)')
POSIX = re.compile(r'\bos\.(fork|getuid|geteuid|killpg|setsid|mkfifo|sched_getaffinity)\b|\bSIGKILL\b|[\'"]fork[\'"]'
                   r'|^\s*(import|from) (resource|fcntl|pwd|grp|termios|pty)\b|[\'"]/(tmp|dev|proc)/')
SKIPS = re.compile(r'@unittest\.(skip|expectedFailure)|@pytest\.mark\.(skip|xfail)|\bskipTest\(|pytest\.skip\(')


def git(tree, *args):
    return subprocess.run(['git', '-C', str(tree), *args], check=True, stdout=subprocess.PIPE).stdout.decode('utf-8')


def files(tree):
    """Path -> blob ID of every tracked file."""
    rows = (line.split('\t', 1) for line in git(tree, 'ls-files', '-s', '-z').split('\0') if line)
    return {path: meta.split()[1] for meta, path in rows}


def added_lines(old, new):
    """Lines of ``new`` that ``old`` lacks, with their numbers."""
    spare = collections.Counter(x.strip() for x in old.splitlines())
    for number, line in enumerate(new.splitlines(), 1):
        if spare[line.strip()] > 0:
            spare[line.strip()] -= 1
        elif line.strip():
            yield number, line


def module_name(path):
    for root in sorted(ROOTS, key=len, reverse=True):
        base = '' if root == '.' else root + '/'
        if path.startswith(base):
            parts = path[len(base):-3].split('/')
            if parts[-1] == '__init__':
                parts = parts[:-1]
            return '.'.join(parts)


def bound_names(tree):
    """Names a module defines at its top level, or None when that cannot be read off."""
    names, todo = set(), list(tree.body)
    while todo:
        node = todo.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
            if node.name == '__getattr__':
                return None
        elif isinstance(node, ast.ImportFrom) and any(a.name == '*' for a in node.names):
            return None
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name).split('.')[0] for a in node.names)
        else:
            for child in ast.walk(node):
                if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                    names.add(child.id)
                elif isinstance(child, ast.Call) and getattr(child.func, 'id', '') in ('globals', 'setattr', 'exec'):
                    return None
            todo += [c for c in ast.iter_child_nodes(node) if isinstance(c, ast.stmt)]
            todo += [c for h in getattr(node, 'handlers', []) for c in h.body]
    return names


def outline(path):
    """What one file defines and what it imports, or None when it does not parse."""
    try:
        module = ast.parse(path.read_bytes())
    except SyntaxError:
        return None
    imports = []
    for node in ast.walk(module):
        if isinstance(node, ast.Import):
            imports.append((0, None, [a.name for a in node.names]))
        elif isinstance(node, ast.ImportFrom):
            imports.append((node.level, node.module or '', [a.name for a in node.names]))
    return bound_names(module), imports


def outlines(tree, listing, known, pool):
    """Outline of every Python file by blob ID. Files that ``known`` holds are not read again."""
    todo = {blob: tree / path for path, blob in listing.items() if path.endswith('.py') and blob not in known}
    return {**known, **dict(zip(todo, pool.map(outline, todo.values(), chunksize=20)))}


def broken_imports(tree, listing, known):
    """Imports of this repository's own modules or names that do not exist, lazy ones included."""
    parsed = {path: known[blob] for path, blob in listing.items() if path.endswith('.py') and known[blob]}
    found = set()
    modules = {module_name(p): names for p, (names, _) in parsed.items()}
    packages = {name.rsplit('.', n)[0] for name in modules for n in range(1, name.count('.') + 1)}
    ours = {name.split('.')[0] for name in modules if name} - {'tests', 'setup'}
    for path, (_, imports) in parsed.items():
        here = module_name(path)
        parent = here if path.endswith('__init__.py') else here.rpartition('.')[0]
        for level, base, items in imports:
            if base is None:
                wanted = [(name, None) for name in items]
            else:
                if level:
                    top = parent.split('.')[:len(parent.split('.')) - level + 1]
                    base = '.'.join(top + ([base] if base else []))
                wanted = [(base, name) for name in items]
            for name, item in wanted:
                if name.split('.')[0] not in ours:
                    continue
                if name not in modules and name not in packages:
                    # A script folder puts its own files on the path.
                    if not any((tree / pathlib.Path(path).parent / (name.replace('.', '/') + end)).exists()
                               for end in ('.py', '')):
                        found.add((path, f'imports {name}, which does not exist'))
                elif item not in (None, '*'):
                    names = modules.get(name, set())
                    if names is not None and item not in names and f'{name}.{item}' not in modules \
                            and f'{name}.{item}' not in packages and item not in ('__file__', '__doc__', '__name__'):
                        found.add((path, f'imports {item} from {name}, which has no such name'))
    return found


def flakes(tree, paths):
    rows = collections.Counter()
    if not paths:       # without a path, pyflakes waits for standard input
        return rows
    done = subprocess.run([sys.executable, '-m', 'pyflakes', *paths], cwd=tree, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for line in done.stdout.decode('utf-8', 'replace').splitlines():
        match = re.match(r'(.+?\.py):\d+(?::\d+)?:? (.*)', line)
        if match:
            rows[match.group(1), re.sub(r'line \d+', 'line N', match.group(2))] += 1
    return rows


def self_deleting(text):
    """Job objects that delete themselves in the thread they run in. That can freeze the window for good: Qt holds a
    connection lock there while PySide waits for Python's lock, which the window may hold (reviews/window_freeze)."""
    moved = set(re.findall(r'([\w.]+)\.moveToThread\(', text))
    return collections.Counter(name for name in re.findall(r'\.connect\(([\w.]+)\.deleteLater\)', text) if name in moved)


def called(node):
    """Name of the function that a call uses."""
    return node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')


def openings(text):
    """Every call in a file that may open a text file."""
    return [node for node in ast.walk(ast.parse(text))
            if isinstance(node, ast.Call) and called(node) in ('open', 'read_text', 'write_text')]


def deleted_locals(path):
    """Names that a function deletes. Pyflakes then calls them undefined in its nested functions."""
    return {target.id for function in ast.walk(ast.parse(path.read_bytes()))
            if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
            for node in ast.walk(function) if isinstance(node, ast.Delete)
            for target in node.targets if isinstance(target, ast.Name)}


def tests_of(text):
    """Test name -> source of the test, for one file."""
    result = {}
    for node in ast.parse(text).body:
        group = node.body if isinstance(node, ast.ClassDef) else [node]
        for item in group:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name.startswith('test'):
                name = f'{node.name}.{item.name}' if isinstance(node, ast.ClassDef) else item.name
                result[name] = ast.unparse(item)
    return result


def main(base, cand):
    with concurrent.futures.ProcessPoolExecutor(min(3, os.cpu_count() or 1)) as pool:
        return compare(pathlib.Path(base).resolve(), pathlib.Path(cand).resolve(), pool)


def compare(base, cand, pool):
    old, new = files(base), files(cand)
    changed = [p for p in new if old.get(p) != new[p]]
    out = []
    bad = lambda path, text: out.append(('BAD ', path, text))
    look = lambda path, text: out.append(('LOOK', path, text))

    # The slow parts run beside the rest.
    python = [p for p in changed if p.endswith('.py')]
    jobs = [pool.submit(flakes, base, [p for p in python if p in old]), pool.submit(flakes, cand, python)]

    folded = collections.Counter(p.lower() for p in new)
    for path in changed:
        data = (cand / path).read_bytes()
        before = (base / path).read_bytes() if path in old else b''
        if folded[path.lower()] > 1:
            bad(path, 'differs from another file only in upper and lower case, which Windows cannot hold')
        if re.search(r'[<>:"|?*\\]|[ .]$', path) or re.search(r'(^|/)(con|prn|aux|nul|com\d|lpt\d)(\.|/|$)', path, re.I):
            bad(path, 'is not a legal file name on Windows')
        if len(path) > 170:
            look(path, f'is {len(path)} characters long; Windows stops at 260 with the install folder')
        if len(data) > 500_000:
            look(path, f'{len(data) / 1e6:.1f} MB')
        if PROTECTED.search(path):
            look(path, 'is a launcher, dependency, packaging, CI or native file')
        if b'\0' in data[:8000]:
            look(path, f'binary, {len(data):,} bytes')
            continue
        if before and (b'\r\n' in before) != (b'\r\n' in data):
            look(path, 'line endings changed')
        try:
            text, was = data.decode('utf-8'), before.decode('utf-8', 'replace')
        except UnicodeDecodeError:
            bad(path, 'is not UTF-8')
            continue
        if re.search(r'^(<{7}|>{7}|={7})( |$)', text, re.M) and not re.search(r'^(<{7}|>{7}|={7})( |$)', was, re.M):
            bad(path, 'holds a merge conflict marker')
        if path.endswith('.json'):
            try:
                json.loads(text)
            except ValueError as error:
                bad(path, f'is not valid JSON: {error}')
        for number, line in added_lines(was, text):
            if PRIVATE.search(line):
                bad(f'{path}:{number}', f'looks like private data: {PRIVATE.search(line).group()[:40]}')
            if path.endswith('.py') and POSIX.search(line) and '/tests/' not in path:
                look(f'{path}:{number}', f'may not work on Windows: {line.strip()[:110]}')
            if path.endswith('.py') and SKIPS.search(line):
                look(f'{path}:{number}', f'skips a test: {line.strip()[:110]}')
        if path.endswith('.py'):
            try:
                compile(text, path, 'exec', dont_inherit=True)
            except SyntaxError as error:
                bad(f'{path}:{error.lineno}', f'does not compile: {error.msg}')
                continue
            if '/tests/' in path:
                continue
            for name, times in (self_deleting(text) - self_deleting(was)).items():
                bad(path, f'{name} deletes itself in its own thread, which can freeze the window ({times} times)')
            known = {ast.unparse(node) for node in openings(was)}
            for node in openings(text):
                if ast.unparse(node) in known:
                    continue
                name = called(node)
                mode = next((k.value for k in node.keywords if k.arg == 'mode'), None)
                place = 0 if isinstance(node.func, ast.Attribute) else 1
                if mode is None and name == 'open' and len(node.args) > place:
                    mode = node.args[place]
                binary = isinstance(mode, ast.Constant) and isinstance(mode.value, str) and 'b' in mode.value
                plain = isinstance(node.func, ast.Name) or name in ('read_text', 'write_text')
                if plain and not binary \
                        and not any(k.arg == 'encoding' or k.arg is None for k in node.keywords) \
                        and not (name == 'read_text' and node.args) and not (name == 'write_text' and len(node.args) > 1):
                    look(f'{path}:{node.lineno}', f'text file without an encoding: {ast.unparse(node)[:90]}')

    for path in old:
        if path not in new:
            look(path, 'was removed')
        elif '/tests/' in path and path.endswith('.py') and path in changed:
            a, b = tests_of((base / path).read_text('utf-8')), tests_of((cand / path).read_text('utf-8'))
            for name in a:
                if name not in b:
                    bad(path, f'test {name} is gone')
                elif a[name] != b[name]:
                    look(path, f'existing test {name} was edited')

    before, after = (job.result() for job in jobs)
    for (path, message), count in sorted((after - before).items()):
        name = re.search(r"undefined name '(\w+)'", message)
        if name and (hasattr(builtins, name.group(1)) or name.group(1) in deleted_locals(cand / path)):
            look(path, f'{message}, or used in a nested function that runs before its del')
        elif 'undefined name' in message or 'redefinition' in message or 'referenced before' in message:
            bad(path, message)
        else:
            look(path, message)
    known = outlines(cand, new, {}, pool)
    for path, message in sorted(broken_imports(cand, new, known) - broken_imports(base, old, outlines(base, old, known, pool))):
        bad(path, message)

    # A manifest beside a native library states its checksum.
    for path in new:
        if path.endswith(('.dll', '.so')):
            digest = hashlib.sha256((cand / path).read_bytes()).hexdigest()
            notes = [q for q in new if q.endswith(('.json', '.txt', '.sha256')) and pathlib.Path(q).parent == pathlib.Path(path).parent]
            texts = [(cand / q).read_text('utf-8', 'replace') for q in notes]
            stated = [t for t in texts if pathlib.Path(path).name in t and re.search(r'\b[0-9a-f]{64}\b', t)]
            if stated and not any(digest in t for t in stated):
                bad(path, 'does not match the checksum stated beside it')

    for kind, path, text in out:
        print(f'{kind} {path}: {text}')
    count = sum(1 for kind, _, _ in out if kind == 'BAD ')
    print(f'{len(changed)} files added or changed, {sum(1 for p in old if p not in new)} removed; '
          f'{count} bad, {len(out) - count} to look at')
    return 1 if count else 0


if __name__ == '__main__':
    raise SystemExit(main(*sys.argv[1:3]))
