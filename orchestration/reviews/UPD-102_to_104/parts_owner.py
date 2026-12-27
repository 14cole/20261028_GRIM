"""Which builds without a window are stopped because a parts file belongs to another vehicle, and which are not.

With wings, lines and points; after a rebuild with other parts; when the two hold the same parts; with a chain of three names.
In a version without wing parts (since UPD-120) a point feature takes the wing's place in every case.
"""
import contextlib, io, os, sys
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
import tests.test_assembly_grim as t
from tests.test_assembly_grim import *      # noqa
from tests import test_assembly_features as shared
from tests.test_assembly_features import load, amplitude

WINGS = hasattr(t, 'WingRecipes')


class W(t.WingRecipes if WINGS else t.SavedVehicles):
    def runTest(self): pass

    def setUp(self):
        super().setUp()
        if not WINGS:
            shared.write_point_response(self.dir / 'cavity.grim', shared.handed_point_response(2., 2., .02, shared.GHZ, height=.01, first=0.))
            shared.write_points(self.dir / 'points.csv', [['p1', 'cavity', .05, .1, .1, 0, 0, 1, 1, 0, 0]])

    def values(self, **options):
        if WINGS:
            return super().values(**options)
        point = dict(point_locations_csv='points.csv', point_datasets={'cavity': 'cavity.grim'}) if options.pop('wings', None) is None else {}
        return super().values(**{**point, **options})

    def go(self, command, path):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = headless.main(['--quiet', command, str(path)] + (['--acknowledge-warnings'] if command == 'run' else []))
        said = [x for x in out.getvalue().splitlines() if 'holds the parts' in x or 'Error' in x]
        return code, (said[0][:170] if said else '')

    def case(self, name, first, second, one, two, again=None):
        for f in self.dir.glob('x*.grim'): f.unlink()
        a, b = self.save(self.values(output_grim=first, **one), 'a.assembly.json'), self.save(self.values(output_grim=second, **two), 'b.assembly.json')
        print(f'--- {name}\n  {first}:', *self.go('run', a))
        parts = sorted(x.name for x in self.dir.glob('x*_parts.grim')); before = {p: (self.dir/p).read_bytes() for p in parts}
        for command in ('validate', 'run'): print(f'  {second}, {command}:', *self.go(command, b))
        for p in parts: print('  ', p, 'unchanged' if (self.dir/p).read_bytes() == before[p] else 'REPLACED')
        if again is not None:
            c = self.save(self.values(output_grim=first, **again), 'c.assembly.json'); print(f'  {first} again with other parts:', *self.go('run', c))
            whole, body, p = (amplitude(load(self.dir/n)) for n in (first, 'body.grim', parts[0])); print('   vehicle - body - its parts:', abs(whole-body-p).max())


w = W(); w.setUp()
try:
    print('values that a recipe has here:', sorted(k for k, v in vars(w.values()).items() if v not in ('', None, {}, [], (), False, set()))[:30])
    w.case('wing and line, then the wing alone', 'x_vehicle.grim', 'x.grim', {}, dict(line_locations_csv='', line_datasets={}), dict(line_locations_csv='', line_datasets={}))
    w.case('line, then a wing', 'x.grim', 'x_vehicle.grim', dict(wings=[]), dict(line_locations_csv='', line_datasets={}))
    w.case('the same parts for both', 'x_vehicle.grim', 'x.grim', {}, {})
    w.case('names that do not share a parts file', 'x_vehicle.grim', 'x2.grim', {}, dict(wings=[]))
    # a vehicle of a new run in place of a file that was made before the parts file existed
    w.case('first build of a new name', 'x_vehicle.grim', 'x_vehicle.grim', {}, dict(wings=[]))
finally: w.doCleanups()
