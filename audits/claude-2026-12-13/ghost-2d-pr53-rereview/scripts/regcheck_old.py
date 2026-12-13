"""Does the new rank regression detect the rule of 8c9a819?  usage: regcheck_old.py NEWROOT OLD_hierarchical.py
Runs Codex's --check-contact-rank with the old _contact_order substituted in memory; a non-zero exit is the expected outcome."""
import importlib.util, runpy, sys
root, oldfile = sys.argv[1:3]; sys.path.insert(0, root)
import ghost_backend.linalg.hierarchical as hf
spec = importlib.util.spec_from_file_location('old_hier', oldfile); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
hf._contact_order = old._contact_order
sys.argv = ['benchmark_twod_asymmetric.py', 'slabs4', 'compressed', '--check-contact-rank']
runpy.run_path(root + '/scripts/benchmark_twod_asymmetric.py', run_name='__main__')
