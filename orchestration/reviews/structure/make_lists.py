"""Write unused_code.md: what the trial removal took out. make_lists.py LIST.json KEEP.txt OUT.md"""
import collections, json, sys
rows = json.load(open(sys.argv[1])); keep = [l.split() for l in open(sys.argv[2]) if l.strip() and not l.startswith('#')]
full = lambda r: (r['owner'] + '.' if r['owner'] else '') + r['name']
kept = lambda r: any(r['file'] == f and (n == '*' or n == full(r) or full(r).startswith(n + '.')) for f, n in keep)
gone = collections.defaultdict(list); stay = collections.defaultdict(list)
for r in rows: (stay if kept(r) else gone)[r['file']].append(r)
size = lambda rs: sum(r['end'] - r['line'] + 1 for r in rs)
out = ['# Unused functions and classes on `main` 6c231f85', '',
       f'{sum(map(len, gone.values()))} definitions with {sum(map(size, gone.values())):,} lines that no part of the program, no test and no study names. All of them were taken out in the trial.', '',
       '| File | Lines | Definitions (lines) |', '|---|---:|---|']
for f, rs in sorted(gone.items(), key=lambda t: -size(t[1])):
    out.append(f'| `{f}` | {size(rs)} | ' + ', '.join(f'`{full(r)}` {r["end"] - r["line"] + 1}' for r in sorted(rs, key=lambda r: r['line'])) + ' |')
out += ['', '## Also unused, but not taken out', '',
        'Methods of a loaded dataset and functions that a guide describes: own scripts can call them.', '', '| File | Lines | Definitions |', '|---|---:|---|']
for f, rs in sorted(stay.items(), key=lambda t: -size(t[1])): out.append(f'| `{f}` | {size(rs)} | ' + ', '.join(f'`{full(r)}`' for r in sorted(rs, key=lambda r: r['line'])) + ' |')
open(sys.argv[3], 'w').write('\n'.join(out) + '\n')
