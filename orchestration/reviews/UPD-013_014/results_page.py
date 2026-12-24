"""The Results page against plain means and medians of the saved vehicle.

A: azimuths stored as 0 to 60 and 300 to 355. B: 0 to 90 built on a body that holds the full turn. C: another vehicle opened after a build.
"""
from kit import *
panel, space = open_tab()
page = space.response_comparison
drawn = lambda: p.pump(lambda: page._thread is None and page._pending is None, timeout=30, what='the results')


def show(frequency=3.5, elevation=10., polarization='HH', rows=9):
    for combo, value in ((page.frequency, frequency), (page.elevation, elevation), (page.polarization, polarization)):
        drawn()
        combo.setCurrentIndex(combo.findData(value))
    drawn()
    for row in range(min(rows, page.table.rowCount())):
        print('   shown ', ' | '.join(page.table.item(row, c).text() for c in range(6)))


def truth(name, field, azimuths):
    power = 4 * np.pi * np.abs(field) ** 2
    level = lambda x: 10 * np.log10(x)
    print(f'   truth  {name}: peak {level(power.max()):.1f} at {azimuths[power.argmax()]:g}, average {level(power.mean()):.1f}, '
          f'median {level(np.median(power)):.1f}')


def azimuths(text):
    panel.study_fields['study_azimuths_deg'].setText(text)
    panel.study_fields['study_azimuths_deg'].editingFinished.emit()
    settle()


CUT = (slice(None), 1, 1, 1)
turn = np.arange(0., 360., 5.)
body_file('turn.grim', az=turn)
panel.clear_all()
settle()
browse(panel.base_picker, 'turn.grim')
browse(panel.surface_picker, 'body.stl')
choose(panel.surface_units, 'meters')
choose(panel.coordinate_units, 'inches')
add_from_csv('point', 'points.csv')
for name in panel.point_mapping.missing_ids():
    set_response('point', name, name + '.grim')
print('A: 0 to 60 and 300 to 355 deg, every 5 deg')
nose = np.r_[np.arange(0., 61., 5.), np.arange(300., 356., 5.)]
azimuths(','.join(f'{a:g}' for a in nose))
whole = build('nose.grim')[CUT]
stored = RcsGrid.load('nose.grim').azimuths
truth('Whole vehicle', whole, stored)
truth('Body', field('turn.grim')[np.isin(turn, stored)][CUT], stored)
show()
print('B: 0 to 90 deg of a body that holds the full turn')
azimuths('0:90:5')
truth('Whole vehicle', build('quarter.grim')[CUT], turn[turn <= 90])
truth('Body over 0 to 90', field('turn.grim')[turn <= 90][CUT], turn[turn <= 90])
show(rows=2)
print('C: build one vehicle, then open another one and check its placements')
panel.clear_all()
settle()
browse(panel.base_picker, 'turn.grim')
browse(panel.output_picker, 'second.grim')
panel.save_recipe_path(str(p.work / 'second.assembly.json'))
settle()
start_vehicle()
build('first.grim')
p.files.append(p.work / 'second.assembly.json')
panel.load_recipe_button.click()
settle()
panel.preview_button.click()
settle()
print('   next step:', panel.next_step_label.text(), '| second.grim exists:', (p.work / 'second.grim').exists())
problems()
