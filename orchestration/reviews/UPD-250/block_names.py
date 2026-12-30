"""block_names.py CHECKOUT SEED SECONDS: Exodus files of two to five blocks with random names (many of them alike, or like the names that GRIM gives) and numbers: every block must be read with a name of its own,
a name that occurs once must stay, and the name must hold the block's number where it was changed. The same for the blocks in another order."""
import sys, tempfile, time; sys.dont_write_bytecode = True; tree = sys.argv[1]; sys.path[:0] = [tree, tree+'/tools/GHOST', tree+'/GRIM_Backend/tests']
import numpy as np
from GRIM_Backend.tests import test_assembly_surface_files as F
class One(F.Exodus):
    def runTest(self): pass
one = One(); one.setUp(); rng = np.random.default_rng(int(sys.argv[2])); end = time.time()+float(sys.argv[3]); count = dict(files=0, twice=0, changed_a_single_one=0, without_its_number=0, order=0); shown = 0
while time.time() < end:
    n = int(rng.integers(2, 1+min(5, len(F.QUADS)))); numbers = [int(x) for x in rng.choice(np.arange(1, 9), n, replace=False)]
    given = [str(rng.choice(['fin', 'fin (1)', 'fin (2)', 'fin (3)', 'fin (1) (1)', '', 'Block 2', 'Block 3', 'nose'])) for _ in range(n)]
    def read(order):
        blocks = [(numbers[k], 'SHELL4', F.QUADS[k:k+1]) for k in order]; return dict(zip([numbers[k] for k in order], one.mesh(F.CORNERS, blocks, tuple(given[k] for k in order))[2]))
    order = list(range(n)); got = read(order); shown_as = {k: name or f'Block {k}' for k, name in zip(numbers, given)}; count['files'] += 1; wrong = None
    if len(set(got.values())) < n: count['twice'] += 1; wrong = 'twice'
    elif any(list(shown_as.values()).count(shown_as[k]) == 1 and got[k] != shown_as[k] for k in numbers): count['changed_a_single_one'] += 1; wrong = 'a single name was changed'
    elif any(got[k] != shown_as[k] and not got[k].endswith(f'({k})') for k in numbers): count['without_its_number'] += 1; wrong = 'without its number'
    again = read(list(rng.permutation(n)))
    if again != got: count['order'] += 1; wrong = wrong or 'another order gives other names'
    if wrong and shown < 4: shown += 1; print('  ', wrong, numbers, given, got, again)
print(tree.rsplit('/', 1)[-1], 'seed', sys.argv[2], count)
