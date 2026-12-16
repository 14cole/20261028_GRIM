"""Fault injection for scripts/check_twod_scalar_far.py of PR #75.  The product script is loaded as text and run from a private copy with one
fault each; nothing in the tree is changed.  usage: n75.py TREE/tools/GHOST OUT.json"""
import json, os, shutil, subprocess, sys, tempfile
root, out = sys.argv[1:3]; src = open(os.path.join(root, 'scripts', 'check_twod_scalar_far.py')).read(); rep = {}
COUNT = '''
from ghost_backend.twod.assembly.native import far as _f
_orig = _f.far_block; _n = [0, 0]
def _counted(*a, **k):
    r = _orig(*a, **k); _n[0] += 1; _n[1] += r is not None; return r
_f.far_block = _counted
import atexit; atexit.register(lambda: print('FAR_BLOCK calls %d accepted %d' % tuple(_n), flush=True))
'''
FAULTS = {
 'none': lambda s: s,
 'count_calls': lambda s: s.replace("suite = unittest.TestSuite()", COUNT + "suite = unittest.TestSuite()"),
 'compile_error': lambda s: s.replace("'-DGHOST_NO_AVX',", "'-DGHOST_NO_AVX', '-Dghost_far_block=(',"),
 'missing_flux_export': lambda s: s.replace("'-DGHOST_NO_AVX',", "'-DGHOST_NO_AVX', '-Dghost_far_flux_p1=ghost_renamed',"),
 'missing_far_export': lambda s: s.replace("'-DGHOST_NO_AVX',", "'-DGHOST_NO_AVX', '-Dghost_far_block=ghost_renamed',"),
 'library_deleted_after_build': lambda s: s.replace("        # Start fresh", "        (stage / library).unlink()\n        # Start fresh"),
 'shipped_library_loaded_instead': lambda s: s.replace("from ghost_backend.twod.assembly.native import far, library_path", "import ghost_backend.twod.assembly.native as _n\n_n.library_path = lambda name: __import__('pathlib').Path(r'%s')/'ghost_backend/twod/assembly/native'/('libghost_%%s.so' %% name)\nfrom ghost_backend.twod.assembly.native import far, library_path" % root),
 'native_table_missing_forces_skips': lambda s: s.replace("        # Start fresh", "        (stage / native / 'libghost_table.so').unlink()\n        # Start fresh"),
 'no_tests_found': lambda s: s.replace("'test_twod_far_accumulation.py'", "'test_twod_no_such_file.py'"),
 'failing_test': lambda s: s.replace("suite = unittest.TestSuite()", "from ghost_backend.twod.assembly.native import far as _f\n_o = _f.far_block\n_f.far_block = lambda *a, **k: (lambda r: r if r is None else tuple(x*(1+1e-9) if hasattr(x, 'dtype') else x for x in r) if isinstance(r, tuple) else r*(1+1e-9))(_o(*a, **k))\nsuite = unittest.TestSuite()"),
 'shipped_copied_over_scalar_build': lambda s: s.replace("        # Start fresh", "        shutil.copyfile(root / library, stage / library)\n        # Start fresh"),
}
for name, fault in FAULTS.items():
    text = fault(src)
    if name != 'none' and text == src: rep[name] = dict(error='fault not applied'); continue
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(os.path.join(root, 'scripts'), os.path.join(d, 'scripts'), ignore=shutil.ignore_patterns('__pycache__'))
        for folder in ('ghost_backend', 'tests'): os.symlink(os.path.join(root, folder), os.path.join(d, folder))
        open(os.path.join(d, 'scripts', 'check_twod_scalar_far.py'), 'w').write(text)
        r = subprocess.run([sys.executable, os.path.join(d, 'scripts', 'check_twod_scalar_far.py')], capture_output=True, text=True, cwd=d)
    tail = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]
    rep[name] = dict(exit=r.returncode, ran=[l for l in tail if l.startswith('Ran ')], calls=[l for l in tail if l.startswith('FAR_BLOCK')], last=tail[-1][:200] if tail else '')
    print('%-36s exit %d  %s %s | %s' % (name, r.returncode, rep[name]['ran'], rep[name]['calls'], rep[name]['last'][:150]), flush=True)
json.dump(rep, open(out, 'w'), indent=1)
