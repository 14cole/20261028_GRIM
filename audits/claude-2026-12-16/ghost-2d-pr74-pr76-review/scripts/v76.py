"""Verify both native manifests of a tree: binary size and SHA-256, source SHA-256 in the tree and at the manifest's source_commit, ELF exports,
needed libraries and symbol versions (Linux), PE exports and COFF timestamp (Windows).  usage: v76.py TREE/tools/GHOST REPO OUT.json"""
import hashlib, json, re, subprocess, sys, struct
from pathlib import Path
root, repo, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]; rep = {}; ok = True
sha = lambda b: hashlib.sha256(b).hexdigest()
def show(commit, path):
    r = subprocess.run(['git', '-C', repo, 'show', '%s:tools/GHOST/%s' % (commit, path)], capture_output=True)
    return r.stdout if r.returncode == 0 else None
def pe_exports(b):
    pe = struct.unpack_from('<I', b, 60)[0]; nsec = struct.unpack_from('<H', b, pe+6)[0]; opt = pe+24; size_opt = struct.unpack_from('<H', b, pe+20)[0]
    ts = struct.unpack_from('<I', b, pe+8)[0]; rva, _ = struct.unpack_from('<II', b, opt+112); secs = []
    for i in range(nsec):
        o = opt+size_opt+40*i; vs, va, rs, ro = struct.unpack_from('<IIII', b, o+8); secs.append((va, max(vs, rs), ro))
    off = lambda r: next(ro+r-va for va, sz, ro in secs if va <= r < va+sz)
    e = off(rva); n = struct.unpack_from('<I', b, e+24)[0]; names = off(struct.unpack_from('<I', b, e+32)[0]); res = []
    for i in range(n):
        p = off(struct.unpack_from('<I', b, names+4*i)[0]); res.append(b[p:b.index(b'\0', p)].decode())
    return res, ts
for mf in ('NATIVE_LIBRARIES_LINUX.json', 'NATIVE_LIBRARIES.json'):
    m = json.loads((root/mf).read_text()); commit = m.get('source_commit'); rows = []
    for e in m['libraries']:
        b = (root/e['path']).read_bytes(); s = (root/e['source']).read_bytes(); row = dict(path=e['path'], bytes_ok=len(b) == e['bytes'], sha_ok=sha(b) == e['sha256'], source_ok=sha(s) == e['source_sha256'])
        if commit:
            at = show(commit, e['source']); row['source_at_commit_ok'] = at is not None and sha(at) == e['source_sha256']
            old = show('4f97977bf7f295ee30c0ac2078749e2b158225cd', e['source']); row['source_at_old_pointer_ok'] = old is not None and sha(old) == e['source_sha256']
            bat = show(commit, e['path']); row['binary_at_commit_ok'] = bat is not None and sha(bat) == e['sha256']
        if e['path'].endswith('.so'):
            sym = subprocess.run(['nm', '-D', '--defined-only', str(root/e['path'])], capture_output=True, text=True).stdout
            dyn = subprocess.run(['readelf', '-d', '-V', str(root/e['path'])], capture_output=True, text=True).stdout
            row['exports_ok'] = all(re.search(r'\b%s\b' % x, sym) for x in e['required_exports'])
            needed = re.findall(r'\(NEEDED\).*\[(.*?)\]', dyn); row['needed'] = needed; row['needed_ok'] = sorted(needed) == sorted(e.get('needed_libraries', []))
            vers = sorted(set(re.findall(r'Name: ((?:GLIBC|GOMP|OMP)_[0-9.]+)', dyn))); row['versions'] = vers; row['versions_ok'] = vers == sorted(e.get('required_symbol_versions', []))
        else:
            names, ts = pe_exports(b); row['exports_ok'] = all(x in names for x in e['required_exports']); row['coff_timestamp'] = ts
            if 'coff_timestamp' in e: row['timestamp_ok'] = ts == e['coff_timestamp']
        ok &= all(v for k, v in row.items() if k.endswith('_ok') and k != 'source_at_old_pointer_ok'); rows.append(row)
    rep[mf] = dict(source_commit=commit, rows=rows)
    for r in rows: print(mf[:22], r['path'].split('/')[-1], {k: v for k, v in r.items() if k != 'path'})
rep['all_ok'] = bool(ok); print('ALL OK' if ok else 'MISMATCH'); json.dump(rep, open(out, 'w'), indent=1)
