"""UPD-264: a fastener's file in the Assembly tab, through the window.

    PYTHONPATH=orchestration/checks python in_assembly.py CHECKOUT OUT FILES         FILES: the folder with the rocket, as for UPD-186/vehicle_files.py

The file is written as GHOST writes it (save_fastener_grim), with the exact answer for a metal half sphere at the
rocket's frequencies. It is dropped on the
tab together with a CSV of two points on the rocket's skin. What does the window ask, what does the part's page say, does the build say
anything, and is each copy as strong as in the file, straight at its place on the skin?
"""
import sys
from pathlib import Path

sys.argv[4:] = ['none']
HERE_264 = Path(__file__).resolve().parent
__file__ = str(HERE_264.parent / 'UPD-186' / 'vehicle_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nBox_186.question, ')[0], __file__, 'exec'), globals())
Box_186.question, Box_186.warning = answer_186('question'), answer_186('warning')
sys.path.insert(0, str(HERE_264))
from exact import half_sphere                                    # noqa: E402
from ghost_backend.assembly.fields import save_fastener_grim     # noqa: E402
from GRIM_Backend.assembly.gaps import response_traits           # noqa: E402

RADIUS_264, asked_264 = .004, []                                 # meters
place = rocket_170('fastener')
GHZ_264 = [float(f) for f in RcsGrid.load(str(place / 'rocket.grim')).frequencies]
aspects = np.arange(0., 91., 1.)
save_fastener_grim({f: dict(theta_deg=aspects, amp_vv=v, amp_hh=h) for f in GHZ_264 for v, h in [half_sphere(RADIUS_264, [], f, aspects)[:2]]}, str(place / 'bolt.grim'))
lines = (place / 'latches.csv').read_text(encoding='utf-8').splitlines()
(place / 'bolts.csv').write_text('\n'.join(lines[:3]) + '\n', encoding='utf-8')
print('    file says:', sorted(response_traits(place / 'bolt.grim')), '| points:', lines[:3])


def look_264(dialog):
    asked_264.append(dict(title=dialog.windowTitle(), stand_up=dialog.form.isRowVisible(dialog.stand_up), said=dialog.stand_up.said.text() if dialog.form.isRowVisible(dialog.stand_up) else '',
                          files=(Path(dialog.pickers['response'].path()).name, Path(dialog.csv.path()).name), found=dialog.check.text(), problem=dialog.problem.text()))
    dialog.buttons.button(dialog.buttons.StandardButton.Ok).click(); return dialog.result()


kept_264 = p.on_dialog.get('SolidDialog'); p.on_dialog['SolidDialog'] = look_264
for name in [part.name for part in panel.vehicle_parts() if part.kind == 'point']:                    # the rocket's own latches make room
    panel.remove_vehicle_feature('point', name); settle(); wait_160()
before, line = result_170(place, 'without.grim')
say(before is not None, f'the rocket alone is built: {line}')
drop([place / 'bolt.grim', place / 'bolts.csv']); settle(); wait_160()
print('    asked:', asked_264)
parts = [(part.name, part.kind, part.placed) for part in panel.vehicle_parts()]
print('    parts:', parts, '| bar:', repr(panel.next_step_label.text()), '| below:', repr(panel.status_label.text()))
bolt = next((part.name for part in panel.vehicle_parts() if part.kind == 'point'), None)
say(bolt is not None and len(asked_264) == 1, 'dropped with its points it is one 3-D part')
say(asked_264 and not asked_264[0]['stand_up'], 'the window does not ask whether to stand it up')
if bolt:
    panel.show_part('point', bolt); settle()
    from GRIM_Backend.assembly.stand_up_choice import StandUpChoice
    shown = [(w.said.text(), w.box.isChecked()) for w in panel.findChildren(StandUpChoice) if w.isVisibleTo(panel)]
    say(not shown, f'nor does its page: {shown}')
    picture_186('bolt on its page')
    after, line = result_170(place, 'with.grim')
    say(after is not None, f'the rocket with its bolts is built: {line} | {told_186()["below"]!r}')
    print('    notes:', [w for w in (panel.validation_warning_label.text(),) if w][:3], '| rows of problems:', panel.problem_table.rowCount())
    if after is not None:
        # straight at a copy: the field of the bolts alone
        from GRIM_Backend.assembly.headless import Vehicle
        grid, bare = RcsGrid.load(str(place / 'with.grim')), RcsGrid.load(str(place / 'without.grim'))
        assert np.array_equal(grid.azimuths, bare.azimuths) and np.array_equal(grid.elevations, bare.elevations)
        alone = np.asarray(grid.rcs) - np.asarray(bare.rcs); vv = [str(x) for x in grid.polarizations].index('VV')
        exact = {f: 20 * np.log10(np.abs(half_sphere(RADIUS_264, [], f, np.array([0.]))[0][0])) + 10 * np.log10(4 * np.pi) for f in GHZ_264}
        # The first copy sits at +x, its way out of the skin 30 degrees above the waterline; the second is hidden from azimuth 0.
        way = np.array([float(x) for x in lines[1].split(',')])[[0, 2]]; tilt = np.degrees(np.arctan2(way[1], way[0])); at = int(np.argmin(np.abs(grid.azimuths)))
        for pol, number in (('VV', 0), ('HH', 1)):
            for j, e in enumerate(grid.elevations):
                for i, f in enumerate(GHZ_264):
                    right = 20 * np.log10(np.abs(half_sphere(RADIUS_264, [], f, np.array([abs(tilt - e)]))[number][0])) + 10 * np.log10(4 * np.pi)
                    got = 20 * np.log10(np.abs(alone[at, j, i, [str(x) for x in grid.polarizations].index(pol)]))
                    say(abs(got - right) < .05, f'{pol} at azimuth 0, elevation {e:g}, {f:g} GHz: {got:.2f} dBsm, exact for {abs(tilt - e):.1f} degrees from its axis {right:.2f}')
        print('    exact straight on, dBsm:', {f: round(float(v), 2) for f, v in exact.items()}, '| the bolts alone, strongest VV:',
              {float(f): round(float(20 * np.log10(np.abs(alone[:, :, i, vv]).max())), 2) for i, f in enumerate(grid.frequencies)}, 'over', alone.shape)
p.on_dialog['SolidDialog'] = kept_264 if kept_264 else p.on_dialog.pop('SolidDialog')
print('===', 'done')
leave(1 if 'found' in globals() and found else 0)
