"""both.py: ISAR's steps and sectors of the checkout on the path, as old_s/old_g and new_s/new_g. For a comparison set OLD to an earlier checkout."""
import os, sys, types
def load(tree, tag):
    base = f'{tree}/GRIM_Backend/isar/'
    sup = types.ModuleType(tag + '_support'); sys.modules[tag + '_support'] = sup
    exec(compile(open(base + 'support.py').read(), base + 'support.py', 'exec'), sup.__dict__)
    geo = types.ModuleType(tag + '_geometry'); sys.modules[tag + '_geometry'] = geo
    exec(compile(open(base + 'geometry.py').read().replace('from .support', f'from {tag}_support'), base + 'geometry.py', 'exec'), geo.__dict__)
    return sup, geo
old_s, old_g = load(os.environ.get('OLD') or os.environ['TREE'], 'old'); new_s, new_g = load(os.environ['TREE'], 'new')
