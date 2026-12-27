"""UPD-129 in the real window: what the Body part shows, says and builds for bodies from every source.

    PYTHONPATH=orchestration/checks python window_route.py CHECKOUT OUT [PICTURES]
"""
import sys
from pathlib import Path

pictures = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None
mine = Path(__file__).resolve().parent / 'body_axes.py'
exec(compile(mine.read_text(encoding='utf-8').split("with step('a body from a SENTRi table')")[0], str(mine), 'exec'))
source = probe.read_text(encoding='utf-8')
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
window.resize(1500, 900)


def show(name):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        settle()
        window.grab().save(str(pictures / f'{name}.png'))


def body_part(body, turn='', *, clear=True):
    if clear:
        panel.clear_all()
        settle()
    browse(panel.base_picker, body)
    if clear:
        browse(panel.surface_picker, 'body.stl')
        choose(panel.surface_units, 'meters')
        choose(panel.coordinate_units, 'inches')
    if turn != panel.body_turn.text():
        panel.body_more_section.header.setChecked(True)
        panel.body_turn.setText(turn)
        panel.body_turn.editingFinished.emit()
        settle()


def points():
    for kind in ('ball', 'wire'):
        add_copies(kind, f'{kind}.grim', copy_rows(PLACES, kind))


def two_groups():
    """The things that can change the result, and the notes, as the tab lists them."""
    return panel.validation_warning_label.text(), panel.record_notes_label.text()


def outcome(what, body, north, spots=None, parts=('deck', 'left', 'antenna'), wrong=False, check=(), note=(), neither=()):
    """Build, compare what the parts add with the exact field, and look for words in both groups."""
    global count
    count += 1
    total = build(f'out_{count}.grim')
    grid = RcsGrid.load(str(p.work / f'out_{count}_parts.grim'))
    truth = (exact(grid, north, parts=parts) if parts else 0.) + (exact(grid, north, spots) if spots else 0.)
    truth = truth[..., channels_of(grid)]
    clear = True
    if parts:
        one, two = (exact(grid, north, parts=parts, behind=block(grown)) for grown in (-1e-6, 1e-6))
        clear = (np.abs(one - two).max(axis=(2, 3)) < 1e-9)[:, :, None, None]
    off = (np.abs(grid.rcs / np.sqrt(4 * np.pi) - truth) * clear).max() / np.abs(truth).max()
    checks, notes = two_groups()
    missing = [word for word in check if word not in checks] + [word for word in note if word not in notes]
    extra = [word for word in neither if word in checks + notes]
    say((off > .3 if wrong else off < 2e-3) and not missing and not extra,
        f'{what}: off by {off:.1e} of the peak' + (' (it has to be)' if wrong else '') + (f', not told: {missing}' if missing else '') + (f', told: {extra}' if extra else ''))
    for title, text in (('to check', checks), ('note', notes)):
        for line in text.splitlines():
            if any(word in line for word in ('turned', 'counts', 'phi', SAME, ASKS, 'out of place')) and 'library record' not in line:
                print(f'         {title}:', line.strip()[:330])
    return total


count = 0
with step('files'):
    sentri('s0.grim', SPOTS), sentri('s37.grim', SPOTS, 37.), sentri('small.grim', INLET), sentri('small37.grim', INLET, 37.)
    body_file('plain.grim', az=np.arange(0., 360., 10.), **GHOST_FIELD)
    mesh_estimate.estimate_body_from_mesh(p.work / 'body.stl', output_grim=p.work / 'po.grim', units='meters', frequencies_ghz=list(GHZ),
                                          azimuths_deg=np.arange(0., 360., 10.), elevations_deg=[-20., 10., 35.])

with step('a SENTRi body, nothing entered'):
    body_part('s0.grim')
    say(panel.body_turn.text() == '' and not hasattr(panel, 'nose_azimuth'), 'the entry is blank, and there is no nose azimuth')
    points()
    panel.add_piece(str(p.work / 'small.grim'))
    settle()
    outcome('SENTRi body, points and a part in place', 's0.grim', 90., spots=INLET, note=(SAME,), neither=(ASKS,))
    show('sentri')
    panel.show_part('body', '')
    panel.body_more_section.header.setChecked(True)
    show('more options')

with step('a model that was turned'):
    body_part('s37.grim', '37')
    points()
    panel.add_piece(str(p.work / 'small37.grim'))
    settle()
    outcome('turned by 37, entered, body and part', 's37.grim', 127., spots=INLET, neither=(SAME, ASKS))
    body_part('s0.grim', '37', clear=False)             # the entry of the body before is still there
    print('    after choosing another body the entry holds', repr(panel.body_turn.text()), '| next:', panel.next_step_label.text()[:200])

with step('another body after a turn was entered'):
    body_part('s37.grim', '37')
    points()
    build('once.grim')
    panel.body_more_section.header.setChecked(False)
    browse(panel.base_picker, 's0.grim')
    kept = panel.body_turn.text()
    print('    the entry:', repr(kept), '| More options open:', panel.body_more_section.header.isChecked(), '| header:', panel.body_more_section.header.text())
    say(not kept or panel.body_more_section.header.isChecked(), 'a turn that was entered for the body before is gone, or can be seen')
    build('twice.grim')
    told = [line.strip()[:250] for line in '\n'.join(two_groups()).splitlines() if 's0.grim' in line and 'turned by 37' in line]
    say(not kept or bool(told), f'the build says that another file is taken as turned: {told}')
    show('another body')

with step('a file that says nothing'):
    body_part('plain.grim')
    points()
    outcome('says nothing, nothing entered', 'plain.grim', 90., check=(ASKS, 'or -90 if its azimuth 0 is at +y'))
    show('says nothing')
    panel.body_turn.setText('-90')
    panel.body_turn.editingFinished.emit()
    settle()
    outcome('says nothing, -90 entered', 'plain.grim', 0., neither=(SAME, ASKS))
    panel.add_piece(str(p.work / 'small.grim'))
    settle()
    outcome('says nothing, -90 entered, with a SENTRi part in place', 'plain.grim', 0., spots=INLET)

with step('a PO body'):
    body_part('po.grim')
    points()
    outcome('PO, nothing entered', 'po.grim', 90., neither=(SAME, ASKS))
    panel.body_turn.setText('-90')
    panel.body_turn.editingFinished.emit()
    settle()
    try:
        build('refused.grim')
        say(False, 'PO, -90 entered: not refused')
    except Exception as error:
        say('records how it lies on the mesh' in str(error), f'PO, -90 entered: refused: {str(error)[:300]}')
    show('refused')
    for wrong_text in ('nose', '400', '12 deg'):
        panel.body_turn.setText(wrong_text)
        panel.body_turn.editingFinished.emit()
        settle()
        say(not panel.build_button.isEnabled(), f'{wrong_text!r} entered: {panel.next_step_label.text()[:200]}')

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print(bad, 'WRONG')
sys.stdout.flush()
from probe_kit import leave
leave(1 if bad or p.problems else 0)
