"""Both sides are in the CSV already, but not exactly mirrored, as measured or digitized by hand. Does the checkbox count them twice without a word?

    nearly_there.py CHECKOUT

A body of 0.8 x 1 x 0.2 m with a point and a seam on each side; the left ones lie 0 to 20 mm beside the exact mirror image of the right ones.
At 20 mm they may well be features of their own, so silence is fine there.
"""
import sys
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np

from tests import test_assembly_features as shared


class Vehicle(shared.BuildFiles):
    def runTest(self):
        pass


v = Vehicle()
v.setUp()
base = v.body('body.grim', np.arange(0., 360., 15.), (0., 20.))
shared.write_stl(v.dir / 'box.stl', shared.box((.8, 1., .2)))
shared.write_point_response(v.dir / 'cavity.grim', shared.handed_point_response(2., 2., .01, shared.GHZ, height=.01))
mirrored = dict(point_response_settings=dict(cavity=dict(mirror=True)), line_response_settings=dict(seam=dict(mirror=True)))
silent = 0
for millimeters in (0., .05, .2, 1., 5., 20.):
    off = millimeters / 1e3
    shared.write_points(v.dir / 'points.csv', [['right', 'cavity', .2, .1, .1, 0, 0, 1, 1, 0, 0], ['left', 'cavity', -.2 - off, .1, .1, 0, 0, 1, 1, 0, 0]])
    shared.write_lines(v.dir / 'lines.csv', [['r', 'seam', 1, .3, -.2, .1, .3, .3, .1, 0, 0, 1, 0, 0, 1], ['l', 'seam', 1, -.3 - off, .3, .1, -.3 - off, -.2, .1, 0, 0, 1, 0, 0, 1]])
    chosen = dict(point_locations_csv=str(v.dir / 'points.csv'), point_datasets=dict(cavity=str(v.dir / 'cavity.grim')))
    plain = shared.amplitude(v.features(v.plan(base, 'plain.grim', **chosen)))
    plan = v.plan(base, 'both.grim', **chosen, **mirrored)
    both = shared.amplitude(v.features(plan))
    level = 10 * np.log10(np.mean(np.abs(both) ** 2) / np.mean(np.abs(plain) ** 2))
    told = [text for text in plan.validation_warnings if 'twice' in text or 'other side' in text or 'mirror' in text.lower()]
    quiet = level > .5 and not told and millimeters < 10
    silent += quiet
    print(f"{'LOOK ' if quiet else '     '}{millimeters:5.2f} mm beside: {len(plan.point_records)} points, {len(plan.line_records)} lines, features {level:+.1f} dB; "
          f"{'said: ' + told[0][:160] if told else 'nothing said'}", flush=True)
v.doCleanups()
print(f'{silent} cases count twice without a word')
