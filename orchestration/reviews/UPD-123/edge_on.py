"""UPD-124: a copy of a 3-D part that is seen exactly along its own skin, or a little below it, against the exact field of the part.

    PYTHONPATH=orchestration/checks python edge_on.py CHECKOUT OUT

Since UPD-124 such a look reads the part's response at elevation 0, up to 0.25 degrees below its skin, and what hides it is looked for level with the skin,
1/16 of a wavelength above it. Before, the part did not count there. The truth follows the version (see seen_from in the probe).
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
exact = (HERE / 'copies.py').read_text(encoding='utf-8')
__file__ = str(HERE / 'copies.py')
exec(compile(exact[:exact.index('began = time.time()')], __file__, 'exec'))
began = time.time()
solved('latch.grim')
write_stl('body.stl', deck_body())
TOP = [((.05, -.12, .1), UP, 20.), ((-.1, -.3, .1), UP, 250.), ((.15, -.05, .1), UP, None)]


def try_it(name, places, az, el, mesh='body.stl', behind=None, columns='x,y,z,angle', each=False, tall=()):
    with p.step(name):
        body_file('body.grim', az, el)
        clean = field('body.grim')
        start_vehicle(mesh)
        part = 'latch_' + ''.join(c if c.isalnum() else '_' for c in name)
        lines = rows(places) if columns == 'x,y,z,angle' else [','.join(repr(float(v)) for v in (*np.divide(at, INCH), *normal, *turned(normal, angle)[:, 0])) for at, normal, angle in places]
        said = add_copies(part, 'latch.grim', lines, columns)
        for hide in (False, True):
            panel.shadow.setChecked(hide); settle()
            found = build(f'{part}{int(hide)}.grim') - clean
            wanted = truth(of(places), behind if hide else None, az, el)
            up = np.degrees(np.arcsin(np.clip(np.stack([looks(az, el)[0] @ unit(np.array(n, float)) for _a, n, _t in places], -1), -1, 1)))
            right(f"{name}, {'the body hides' if hide else 'nothing hidden'} ({said}; {np.sum(np.abs(up) <= 1e-6)} looks exactly along a skin, {np.sum((up < -1e-6) & (up >= -.25))} a little below)", found, wanted, 1e-3)
            print(f'      strongest at such looks {np.abs(found)[np.any(np.abs(up) <= .25, -1)].max(initial=0) / np.abs(wanted).max():.2f} of the peak', flush=True)
        text = advice()
        if 'lit at none' in text:
            print('      says:', next(line for line in text.splitlines() if 'lit at none' in line)[:200])


try_it('a whole cut at elevation 0, parts on top', TOP, np.arange(0., 360., 5.), np.array([0.]), behind=behind_block)
SIDE = [((-.2, -.3, .02), (-1, 0, 0), None), ((.2, .3, .3), (1, 0, 0), None), ((.05, .5, 0.), (0, 1, 0), 0.)]
try_it('walls from the nose and the tail and from above', SIDE, np.array([0., 90., 180., 270.]), np.array([0., 45., 90.]), behind=behind_block)
# The margin: a tilted look at a flat top, at fractions of a degree above and below.
try_it('just above and below the skin', TOP, np.array([10., 130., 200., 305.]), np.array([-.5, -.3, -.26, -.24, -.2, -.1, -.01, 0., .01, .1, .3]), behind=behind_block)
write_stl('tube.stl', tube_body())
strip = lambda k, y: (np.array([np.sin(a := 2 * np.pi * (k + .5) / 72), 0., np.cos(a)]) * .2 * np.cos(np.pi / 72) + [0, y, 0], (np.sin(a), 0., np.cos(a)))
AROUND = [(*strip(k, y), angle) for k, y, angle in ((3, .1, 0.), (10, -.2, 90.), (14, .3, 200.), (33, 0., -60.), (50, .2, 90.), (62, -.35, None))]
try_it('a tube from the nose and the tail', AROUND, np.array([0., 90., 180., 270.]), np.array([0.]), 'tube.stl')

with p.step('a file that starts above elevation 0'):
    whole = RcsGrid.load(str(p.work / 'latch.grim'))
    high = np.asarray(whole.elevations) >= 2
    RcsGrid(whole.azimuths, whole.elevations[high], whole.frequencies, list(whole.polarizations), rcs=whole.rcs[:, high], units=whole.units, extra=whole.extra).save(str(p.work / 'high.grim'))
    for el in ([10., 35.], [0., 10.]):
        body_file('body.grim', AZ, np.array(el))
        start_vehicle('body.stl')
        said = add_copies('high' + str(int(el[0])), 'high.grim', rows(TOP), 'x,y,z,angle')
        print(f'   elevations {el}: {said} | next: {panel.next_step_label.text()} | build allowed: {panel.build_button.isEnabled()}')
        try:
            right(f'a file from 2 degrees up on looks at {el}', build(f'high{int(el[0])}.grim') - field('body.grim'), truth(of(TOP), behind_block, AZ, np.array(el)), 1e-3)
        except Exception as error:
            print('   not built:', str(error)[:900])

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'][:400], problem.get('trace', '')[-600:])
print('all in', round(time.time() - began, 1), 's')
sys.stdout.flush()
from probe_kit import leave
leave(0)
