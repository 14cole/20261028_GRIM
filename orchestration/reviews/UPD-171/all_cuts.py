"""Results of the Assembly tab over all frequencies and elevations, and Save table, against files that are built without each part.

    PYTHONPATH=orchestration/checks python all_cuts.py CHECKOUT OUT FILES [PART ...]        SEED=…  PICTURES=folder

FILES is a folder that UPD-123/rocket_files.py has written.

numbers    the example rocket, built whole, without each part and with each part alone: the table and the plot for every frequency, elevation,
           polarization and stretch of angles against means and medians that are worked out here from those files
sample     the Interference page: with All it is the strongest frequency and elevation at the angle, with the same numbers as when that is chosen
saved      Save table: the file against the table for several choices; nothing chosen, a file in use, a folder that takes no files, a long name
beside     a saved result beside the vehicle: with the same, with other and with more frequencies and elevations
busy       another choice, New vehicle, a new build and closing GRIM while the parts are being worked out
large=N    a vehicle with N frequencies and 31 elevations: the times, how the window goes on, and the memory
random=N   N random choices, clicks, check marks and builds; after each the table and the plot against the files
"""
import os
import sys
from pathlib import Path

mine_171 = sys.argv[4:] or ['numbers', 'sample', 'saved', 'beside', 'busy', 'large=11', 'random=60']
sys.argv[4:] = ['none']
HERE_171 = Path(__file__).resolve().parent
__file__ = str(HERE_171.parent / 'UPD-170' / 'held_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_170 = ')[0], __file__, 'exec'), globals())
import csv as csv_171
from PySide6.QtCore import QTimer as Timer_171
from PySide6.QtWidgets import QApplication as App_171

def settle(done=lambda: True):
    """As in probe_assembly.py, with more time: a check and a build of many frequencies are two jobs, one after the other."""
    for _ in range(2):
        p.pump(lambda: done() and panel._thread is None and not panel._geometry_preview_timer.isActive(), 240, 'the Assembly tab')


results = space.response_comparison
interference = space.interference_page
NEW_171 = hasattr(results, 'save_table')
rng_171 = np.random.default_rng(int(os.environ.get('SEED', '1')))
print('Results with All and Save table' if NEW_171 else 'Results as before: one frequency and one elevation at a time')
WHOLE_171, BODY_171, ADDED_171 = 'Whole vehicle', 'Body (estimate)', 'All added parts'


# The vehicle, and its files

def turned(place, name, new, angle):
    """The points of an example file, turned around the tube."""
    first, *lines = (place / name).read_text().split('\n')
    rows_ = [line.split(',') for line in lines if line.strip()]
    angle = np.radians(angle)
    out = [first]
    for label, x, y, z in rows_:
        x, z = float(x), float(z)
        out.append(f'{label},{x * np.cos(angle) - z * np.sin(angle):.4f},{y},{x * np.sin(angle) + z * np.cos(angle):.4f}')
    (place / new).write_text('\n'.join(out) + '\n')
    return place / new


def finish_171(seconds=240):
    p.pump(lambda: results._thread is None and results._pending is None and not panel.job_is_running(), seconds, 'the Results page')
    settle()


def wider(path, frequencies, elevations=None):
    """A response with other frequencies and elevations, taken between those that it has."""
    with np.load(path, allow_pickle=False) as archive:
        content = {key: archive[key] for key in archive.files}
    shape = tuple(len(content[key]) for key in ('azimuths', 'elevations', 'frequencies', 'polarizations'))

    def between(values, axis, old, new):
        old, new = np.asarray(old, float), np.asarray(new, float)
        at = np.clip(np.searchsorted(old, new, side='right') - 1, 0, max(0, len(old) - 2))
        if len(old) == 1:
            return np.repeat(values, len(new), axis=axis)
        share = np.clip((new - old[at]) / (old[at + 1] - old[at]), 0, 1).reshape([-1 if n == axis else 1 for n in range(values.ndim)])
        return (np.take(values, at, axis) * (1 - share) + np.take(values, at + 1, axis) * share).astype(values.dtype)
    for key, value in list(content.items()):
        if value.shape == shape:
            value = between(value, 2, content['frequencies'], frequencies)
            content[key] = between(value, 1, content['elevations'], elevations) if elevations is not None else value
    if 'rcs_power' in content and 'rcs_complex' in content:
        raise RuntimeError('both a field and a power are stored')
    content['frequencies'] = np.asarray(frequencies, float)
    if elevations is not None:
        content['elevations'] = np.asarray(elevations, float)
    with path.open('wb') as out:
        np.savez(out, **content)


def vehicle_171(folder='results', frequencies=None, elevations=None):
    """The example rocket with two parts of points and two lines."""
    place = example_files(folder)
    if frequencies is not None:
        wider(place / 'rocket.grim', frequencies, elevations)
        for name in ('fastener.grim', 'seam.grim'):
            wider(place / name, frequencies)
    turned(place, 'fastener.csv', 'bolts.csv', 15.)
    text = (place / 'bolts.csv').read_text().replace(',13.0,', ',-8.0,')
    (place / 'bolts.csv').write_text(text)
    turned(place, 'seam.csv', 'strip.csv', 170.)
    panel.clear_all(); settle()
    quiet_154(drop, [f'{folder}/{name}' for name in EXAMPLE])
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
    panel.add_copies(str(place / 'fastener.grim'), str(place / 'bolts.csv'), 'Bolts'); settle()
    panel.add_line(dict(points_csv=str(place / 'strip.csv'), response=str(place / 'seam.grim'), without_gap='', name='Strip', mirror=False, flip_drawing=False, onto_surface=False)); settle()
    wait_160()
    return place


def names_171():
    """The label of each part in the list, by its key."""
    return {part.key: part.label for part in panel.vehicle_parts() if part.kind != 'body'}


def use_only(*wanted):
    """Check only these parts in the list."""
    for at in range(panel.parts_table.rowCount()):
        item = panel.parts_table.item(at, 0)
        label = panel.parts_table.item(at, 1).text()
        if label in names_171().values():
            on = label in wanted
            if (item.checkState() == Qt.CheckState.Checked) != on:
                item.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
                settle()
    wait_160()


def made_171(place, name):
    """Build into this file, and wait for the Results page."""
    out = place / name
    out.unlink(missing_ok=True); out.with_name(out.stem + '_parts.grim').unlink(missing_ok=True)
    panel.output_picker.set_path(str(out)); panel._output_path_changed(); settle()
    if panel.build_button.isEnabled():
        panel.build_button.click(); wait_160()
    finish_171()
    if not out.is_file():
        raise RuntimeError(f'{name} was not built: {line_170()} {bad_170()}')
    return out


def files_171(place):
    """The vehicle built without each part, with each part alone, and whole at last."""
    labels = list(names_171().values())
    kept = {}
    for label in labels:
        use_only(*(each for each in labels if each != label))
        kept['without', label] = made_171(place, f'without {label}.grim')
        use_only(label)
        made_171(place, f'only {label}.grim')
        kept['only', label] = place / f'only {label}_parts.grim'
    use_only(*labels)
    kept['whole'] = made_171(place, 'whole.grim')
    kept['added'], kept['body'] = place / 'whole_parts.grim', place / 'rocket.grim'
    return kept


# What the page should show, from the files alone

LOADED = {}


def field_171(path, polarization):
    """Azimuths, elevations, frequencies and the field as (azimuth, elevation, frequency) of a file."""
    key = str(path), os.path.getmtime(path)
    if key not in LOADED:
        grid = Grid_again.load(str(path))
        LOADED[key] = (*(np.asarray(axis, float) for axis in (grid.azimuths, grid.elevations, grid.frequencies)),
                       [str(each) for each in grid.polarizations], np.asarray(grid.rcs))
    az, el, f, pol, field = LOADED[key]
    return az, el, f, field[..., pol.index(polarization)]


def power_171(path, frequency, elevation, polarization):
    """RCS in m2 as (azimuth, sample) for one or all of the frequencies and elevations."""
    az, el, f, field = field_171(path, polarization)
    if elevation is not None:
        field = field[:, np.isclose(el, elevation)]
    if frequency is not None:
        field = field[:, :, np.isclose(f, frequency)]
    return az, np.abs(field.reshape(len(az), -1)) ** 2


def level(value):
    with np.errstate(divide='ignore'):
        return 10 * np.log10(value)


def chosen_171(az):
    if results.sector.currentData() == 'all':
        return np.ones(len(az), bool)
    start, stop = results.range_from.value(), results.range_to.value()
    return np.mod(az - start + 1e-6, 360) <= np.mod(stop - start, 360) + 2e-6 if stop - start < 360 else np.ones(len(az), bool)


def table_171(table):
    return [[table.item(row, column).text() if table.item(row, column) else '' for column in range(table.columnCount())] for row in range(table.rowCount())]


def fits_number(text, own, digits=.0501):
    if not np.isfinite(own):
        return text == 'none'
    try:
        return abs(float(text) - own) <= digits
    except ValueError:
        return False


def faults_171(kept, frequency, elevation, polarization):
    """The differences between the page and the files."""
    found = []
    if results._last_result['errors']:
        return [f"the page says {results._last_result['errors']}"]
    rows = {row[0]: row[1:] for row in table_171(results.table)}
    labels = [each[1] for each in kept if each[0] == 'only']
    used = [label for label in labels if label in {part.label for part in panel.vehicle_parts() if part.placed or True}]
    if set(rows) != {WHOLE_171, BODY_171, ADDED_171, *used}:
        found.append(f'rows: {list(rows)}')
    paths = {WHOLE_171: kept['whole'], BODY_171: kept['body'], ADDED_171: kept['added'], **{label: kept['only', label] for label in used}}
    keep, mean = None, {}
    for label, path in paths.items():
        az, power = power_171(path, frequency, elevation, polarization)
        keep = chosen_171(az)
        part = power[keep]
        peak, average, median, at = rows[label][0], rows[label][2], rows[label][3], rows[label][1]
        mean[label] = part.mean()
        if not fits_number(peak, level(part.max())):
            found.append(f'{label}: peak {peak}, from the file {level(part.max()):.3f}')
        if not fits_number(average, level(part.mean())):
            found.append(f'{label}: average {average}, from the file {level(part.mean()):.3f}')
        if not fits_number(median, level(np.median(part))):
            found.append(f'{label}: median {median}, from the file {level(np.median(part)):.3f}')
        if part.max() > 0 and (not at or power[np.isclose(az, float(at))].max() < part.max() * (1 - 1e-5) or not keep[np.isclose(az, float(at))].all()):
            found.append(f'{label}: the peak at {at}, from the file at {az[keep][part.max(axis=1).argmax()]:g}')
    whole = mean[WHOLE_171]
    for label in (ADDED_171, *used):
        without = power_171(kept['body'] if label == ADDED_171 else kept['without', label], frequency, elevation, polarization)[1][keep].mean()
        change, shown = level(without) - level(whole), rows[label][4]
        if not (shown == '0.0' and abs(change) < .0501 or fits_number(shown, change)):
            found.append(f'{label}: if removed {shown}, from the files {change:+.3f}')
    if rows[WHOLE_171][4] or rows[BODY_171][4]:
        found.append(f'if removed for the vehicle or the body: {rows[WHOLE_171][4]!r} {rows[BODY_171][4]!r}')
    ranked = [row[0] for row in table_171(results.table)][1:-1]
    order = [mean[label] for label in ranked]
    if any(later > earlier * (1 + 1e-6) for earlier, later in zip(order, order[1:])):
        found.append(f'the order {ranked}: {[round(float(level(each)), 3) for each in order]}')
    # The plot: the average over the frequencies and elevations at each azimuth.
    base = level(power_171(kept['body'], frequency, elevation, polarization)[1].mean(axis=1))
    lines = {line.get_label(): line for line in results.axes.lines if not line.get_label().startswith('_')}
    checked = {results.table.item(row, 0).text() for row in range(results.table.rowCount()) if results.table.item(row, 0).checkState() == Qt.CheckState.Checked}
    wanted = {WHOLE_171} & checked if results._shows_change() else checked
    if set(lines) != wanted:
        found.append(f'curves {sorted(lines)}, checked {sorted(checked)}')
    for label, line in lines.items():
        own = level(power_171(paths[label], frequency, elevation, polarization)[1].mean(axis=1))
        if results._shows_change():
            own = own - base
        shown = np.asarray(line.get_ydata(), float)
        own = np.where(np.isfinite(own), own, np.nan)
        if shown.shape != own.shape or np.any(np.isnan(shown) != np.isnan(own)) or np.nanmax(np.abs(shown - own), initial=0) > 2e-3:
            found.append(f'{label}: the curve is {np.nanmax(np.abs(shown - own)):.3g} dB off')
    several = len(kept_cuts(kept, frequency, elevation)) > 1
    axis = results.axes.get_ylabel()
    if axis != ('Change from the body alone (dB)' if results._shows_change() else 'Average RCS (dBsm)' if several else 'RCS (dBsm)'):
        found.append(f'the axis says {axis!r}')
    return found


def kept_cuts(kept, frequency, elevation):
    _az, el, f, _field = field_171(kept['whole'], 'VV')
    return [(a, b) for b in (el if elevation is None else [elevation]) for a in (f if frequency is None else [frequency])]


def choice_171(frequency, elevation, polarization):
    """Choose in the three lists. None stands for All."""
    for combo, value in ((results.frequency, frequency), (results.elevation, elevation), (results.polarization, polarization)):
        at = combo.findText('All') if value is None else combo.findData(value)
        if at < 0:
            raise RuntimeError(f'{value} is not in {[combo.itemText(n) for n in range(combo.count())]}')
        if at != combo.currentIndex():
            combo.setCurrentIndex(at)
            finish_171()


def axes_171(kept):
    _az, el, f, _field = field_171(kept['whole'], 'VV')
    every = [None] if NEW_171 else []
    return ([*every, *map(float, f)] if len(f) > 1 else [float(f[0])]), ([*every, *map(float, el)] if len(el) > 1 else [float(el[0])])


SAME_171 = {}


def built_171():
    """The vehicle with its files; built once for the parts that only read it."""
    if not SAME_171:
        SAME_171['place'] = vehicle_171()
        SAME_171['kept'] = files_171(SAME_171['place'])
    elif not str(results._paths[-1][2] if results._paths else '').endswith('whole.grim') or Path(results._paths[-1][2]) != SAME_171['kept']['whole']:
        SAME_171.clear()
        return built_171()
    return SAME_171['place'], SAME_171['kept']


def numbers_():
    SAME_171.clear()                                                # the lists are looked at as they stand after a build
    place, kept = built_171()
    results.sector.setCurrentIndex(0); finish_171()
    print('      parts:', list(names_171().values()), 'frequencies and elevations:', axes_171(kept))
    say([results.frequency.itemText(0), results.elevation.itemText(0)] == (['All', 'All'] if NEW_171 else ['2.0', '0.0']) and results.frequency.currentText() == '2.0',
        f'after a build the lists stand at {results.frequency.currentText()} GHz and {results.elevation.currentText()} deg')
    count, wrong_ones = 0, []
    sectors = [results.sector.itemText(n) for n in range(results.sector.count())]
    print('      stretches of angles:', sectors)
    for polarization in ('VV', 'HH', 'VH'):
        for frequency in axes_171(kept)[0]:
            for elevation in axes_171(kept)[1]:
                choice_171(frequency, elevation, polarization)
                for sector in sectors:
                    results.sector.setCurrentText(sector); p.pump()
                    if sector == 'Custom':
                        start, stop = rng_171.integers(0, 360, 2)
                        results.range_from.setValue(float(start)); results.range_to.setValue(float(stop)); p.pump()
                    count += 1
                    for each in faults_171(kept, frequency, elevation, polarization):
                        wrong_ones.append(f'{frequency} GHz, {elevation} deg, {polarization}, {sector} {results.range_from.value():g} to {results.range_to.value():g}: {each}')
                results.sector.setCurrentIndex(0); p.pump()
    for each in wrong_ones[:12]:
        print('      ', each[:260])
    say(not wrong_ones, f'{count} choices of frequency, elevation, polarization and angles, {len(kept) // 2 - 1} parts: the table and the plot are those of the files')
    choice_171(*(None, None) if NEW_171 else (2., 0.), 'VV')
    results.show_difference.click(); p.pump()
    say(not (bad := faults_171(kept, *(None, None) if NEW_171 else (2., 0.), 'VV')), f'the change from the body alone: {bad[:3]}')
    picture('results_change')
    results.show_difference.click(); p.pump()
    for row in table_171(results.table):
        print('      ', ' | '.join(row))
    picture('results_all')


def sample_():
    SAME_171.clear()                                                # an angle that was chosen before stays, also over builds
    place, kept = built_171()
    if not NEW_171:
        return
    results.sector.setCurrentIndex(0); finish_171()                 # the strongest of all angles
    az, el, f, _field = field_171(kept['whole'], 'VV')
    bad, count = [], 0
    for angle in (None, 37., 90., 211., 359.):
        for polarization in ('VV', 'HH'):
            for frequency, elevation in ((None, None), (3., None), (None, 15.)):
                choice_171(frequency, elevation, polarization)
                if angle is not None:
                    results.choose_angle(angle); p.pump()
                whole = np.abs(field_171(kept['whole'], polarization)[3])
                if frequency is not None:
                    whole = np.where(np.isclose(f, frequency), whole, -1)
                if elevation is not None:
                    whole = np.where(np.isclose(el, elevation)[:, None], whole, -1)
                if angle is not None:
                    whole = np.where(np.isclose(az, angle)[:, None, None], whole, -1)
                at = np.unravel_index(whole.argmax(), whole.shape)
                wanted = f'{f[at[2]]:g} GHz, elevation {el[at[1]]:g}°, {polarization}'
                shown, there = interference.sample.text(), table_171(interference.table)
                count += 1
                if wanted not in shown or interference.azimuth.value() != az[at[0]]:
                    bad.append(f'{angle} {frequency} {elevation}: {shown!r} at {interference.azimuth.value()}, from the file {wanted} at {az[at[0]]:g}')
                choice_171(float(f[at[2]]), float(el[at[1]]), polarization)
                if angle is None:
                    if interference.azimuth.value() != az[at[0]]:
                        bad.append(f'the peak of that sample alone is at {interference.azimuth.value()}')
                if sorted(table_171(interference.table)) != sorted(there):          # parts that return nothing may change places
                    bad.append(f'{wanted} at {az[at[0]]:g}: with All and when it is chosen {[pair for pair in zip(there, table_171(interference.table)) if pair[0] != pair[1]]}')
    for each in bad[:8]:
        print('      ', each[:300])
    say(not bad, f'{count} samples of the Interference page: the strongest one, with the numbers that it has when it is chosen')


def saved_():
    place, kept = built_171()
    if not NEW_171:
        return
    out = place / 'tables'
    out.mkdir(exist_ok=True)
    bad = []
    for number, (frequency, elevation, polarization, sector) in enumerate(((None, None, 'VV', 'All angles'), (3., None, 'HH', 'Custom'), (None, 15., 'VH', 'All angles'), (2., 30., 'VV', results.sector.itemText(1)))):
        choice_171(frequency, elevation, polarization)
        results.sector.setCurrentText(sector); p.pump()
        if sector == 'Custom':
            results.range_from.setValue(330.5); results.range_to.setValue(20.); p.pump()
        path = out / f'table {number} é.csv'
        p.files.append(str(path))
        click(results.save_table)
        shown = table_171(results.table)
        raw = path.read_bytes()
        header, *rows = csv_171.reader(raw.decode('utf-8-sig').splitlines())
        ends = ['All' if frequency is None else str(frequency), 'All' if elevation is None else str(elevation), polarization,
                f'{results.range_from.value():g}', f'{results.range_to.value():g}']
        if [row[:6] for row in rows] != [['' if text == '–' else text for text in row] for row in shown] or any(row[6:] != ends for row in rows):
            bad.append(f'{path.name}: {rows[0]} for {shown[0]} {ends}')
        if results.status.text() != f'Saved {path.name}.' or not raw.startswith(b'\xef\xbb\xbf') or raw.count(b'\r\n') != len(rows) + 1:
            bad.append(f'{results.status.text()!r} {raw[:20]}')
        if number == 0:
            print('      ', header)
            for row in rows[:3]:
                print('      ', row)
        for row in rows:
            for text in row[1:6]:
                if text not in ('', 'none', 'none left'):
                    float(text)
    say(not bad, f'four tables were saved as they are shown: {bad[:2]}')
    results.sector.setCurrentIndex(0)
    before = sorted(each.name for each in out.iterdir())
    p.files.append(''); results.save_table.click(); p.pump()              # nothing is chosen in the dialog
    say(sorted(each.name for each in out.iterdir()) == before, 'the dialog closed without a name: nothing is saved')
    path = out / 'table 0 é.csv'
    with held_170(path):
        p.files.append(str(path)); results.save_table.click(); p.pump()
        say(path.name in results.status.text() and "can't be opened now" in results.status.text(), f'a file in use: {results.status.text()!r}')
    p.files.append(str(path)); results.save_table.click(); p.pump()
    say(results.status.text() == f'Saved {path.name}.', f'afterward: {results.status.text()!r}')
    p.files.append(str(out / 'no such folder' / 'x.csv')); results.save_table.click(); p.pump()
    print(f'      a folder that is not there: {results.status.text()!r}')
    p.files.append(str(out)); results.save_table.click(); p.pump()
    print(f'      a folder in place of a file: {results.status.text()!r}')
    p.files.append(str(out / 'without ending')); results.save_table.click(); p.pump()
    print(f"      a name without an ending: {results.status.text()!r}, {sorted(each.name for each in out.iterdir() if 'without' in each.name)}")
    panel.clear_all(); settle()
    say(not results.save_table.isEnabled() and not table_171(results.table), 'after New vehicle there is no table, and the button is gray')


def beside_():
    place, kept = built_171()
    if not NEW_171:
        return
    results.sector.setCurrentIndex(0); finish_171()                 # all angles, whatever a part before has chosen
    az, el, f, _field = field_171(kept['whole'], 'VV')
    others = {'same': kept['without', 'Bolts']}
    for name, frequencies, elevations in (('more', [2., 2.5, 3., 3.5], [0., 7.5, 15., 22.5, 30.]), ('fewer', [3.], [0., 15., 30.]), ('other', [2., 3.], [0., 15., 25.])):
        others[name] = place / f'{name}.grim'
        shutil_170.copy(kept['without', 'Bolts'], others[name])
        wider(others[name], frequencies, elevations)
    for name, path in others.items():
        results.set_outputs(str(kept['body']), str(kept['added']), str(kept['whole'])); finish_171()
        p.files.append(str(path)); results.add_result.click(); finish_171()
        for frequency, elevation in ((None, None), (3., None), (None, 15.), (3., 15.)):
            choice_171(frequency, elevation, 'VV')
            rows = {row[0]: row[1:] for row in table_171(results.table)}
            says = results.status.text()
            if path.stem in rows:
                _az, own_el, own_f, field = field_171(path, 'VV')
                part = np.abs(field[:, [int(np.flatnonzero(np.isclose(own_el, each))[0]) for each in (el if elevation is None else [elevation])]]
                              [:, :, [int(np.flatnonzero(np.isclose(own_f, each))[0]) for each in (f if frequency is None else [frequency])]]) ** 2
                good = fits_number(rows[path.stem][2], level(part.mean())) and fits_number(rows[path.stem][0], level(part.max())) and fits_number(rows[path.stem][3], level(np.median(part)))
                say(good and not says, f'{name}, {frequency} GHz, {elevation} deg: {rows[path.stem][:4]}, from the file {level(part.max()):.2f} {level(part.mean()):.2f} {level(np.median(part)):.2f} {says!r}')
            else:
                say(name in ('fewer', 'other') and path.name in says, f'{name}, {frequency} GHz, {elevation} deg: not drawn, {says!r}')


def watched(function, seconds=240):
    """Run it to its end; the time, how long the window stood still, and the most memory in MB."""
    import psutil
    process = psutil.Process()
    seen = {'last': time.perf_counter(), 'still': 0., 'most': 0., 'texts': []}

    def beat():
        now = time.perf_counter()
        seen['still'], seen['last'] = max(seen['still'], now - seen['last']), now
        seen['most'] = max(seen['most'], process.memory_info().rss / 2 ** 20)
        text = results.status.text()
        if text and (not seen['texts'] or seen['texts'][-1] != text):
            seen['texts'].append(text)
    clock = Timer_171(); clock.timeout.connect(beat); clock.start(10)
    begun = process.memory_info().rss / 2 ** 20
    start = seen['last'] = time.perf_counter()
    function()
    while results._thread is not None or results._pending is not None:
        App_171.processEvents(); time.sleep(.002)
        if time.perf_counter() - start > seconds:
            raise TimeoutError('the Results page')
    took = time.perf_counter() - start
    clock.stop()
    return took, seen['still'], seen['most'] - begun, seen['texts']


BIG = {}


def big_171(number):
    if BIG.get('number') != number:
        BIG.update(number=number, place=vehicle_171(f'large {number}', np.linspace(2, 3, number), np.arange(31.)))
    begun = time.perf_counter()
    out = made_171(BIG['place'], 'big.grim')
    print(f'      {number} frequencies, 31 elevations, 360 azimuths: built and shown in {time.perf_counter() - begun:.1f} s, {out.stat().st_size / 2 ** 20:.0f} MB')
    return out


def large_(number=11):
    out = big_171(number)
    index = results.frequency.findText('All')
    if index < 0:
        return
    for what, act in (('one frequency, all elevations', lambda: results.elevation.setCurrentIndex(0)), ('all of both', lambda: results.frequency.setCurrentIndex(0)),
                      ('another polarization', lambda: results.polarization.setCurrentIndex(1)), ('one elevation', lambda: results.elevation.setCurrentIndex(5)),
                      ('all of both again', lambda: results.elevation.setCurrentIndex(0))):
        took, still, more, said = watched(act)
        print(f'      {what}: {took:.1f} s, the window stood still for {still:.2f} s at most, {more:.0f} MB more; {len(said)} texts, {said[:3]} … {said[-1:]}')
        say(still < 1. and not results._last_result['errors'], f"{results._last_result['errors']}")
    kept = {'whole': out, 'added': out.with_name('big_parts.grim'), 'body': BIG['place'] / 'rocket.grim'}
    az, power = power_171(out, None, None, results.polarization.currentText())
    row = table_171(results.table)[0]
    say(fits_number(row[1], level(power.max())) and fits_number(row[3], level(power.mean())) and fits_number(row[4], level(np.median(power))), f'{row}, from the file {level(power.max()):.2f} {level(power.mean()):.2f} {level(np.median(power)):.2f}')


def soon(seconds, act):
    """Act while the page is still working."""
    start = time.perf_counter()
    while time.perf_counter() - start < seconds:
        App_171.processEvents(); time.sleep(.002)
    working = results._thread is not None
    act()
    return working


def busy_():
    if not NEW_171:
        return
    out = big_171(21)
    every = lambda: (results.elevation.setCurrentIndex(0), results.frequency.setCurrentIndex(0))
    every()
    working = soon(1., lambda: (results.frequency.setCurrentIndex(results.frequency.findData(2.5)), results.elevation.setCurrentIndex(results.elevation.findData(12.))))
    took = watched(lambda: None)[0]
    az, power = power_171(out, 2.5, 12., results.polarization.currentText())
    row = table_171(results.table)[0]
    say(working and results.frequency.currentText() == '2.5' and results.elevation.currentText() == '12.0' and fits_number(row[3], level(power.mean())), f'another choice while it works: shown {took:.1f} s later, {row}, average from the file {level(power.mean()):.2f}')
    every()
    working = soon(1., lambda: panel.clear_all())
    took = watched(lambda: None)[0]; settle()
    say(working and not table_171(results.table) and 'Build the vehicle' in results.status.text(), f'New vehicle while it works: after {took:.1f} s {results.status.text()!r}')
    BIG.clear()
    out = big_171(21)
    every()
    results_before = results._paths[-1][2]
    working = soon(1., lambda: (panel.output_picker.set_path(str(BIG['place'] / 'next.grim')), panel._output_path_changed(), settle(), panel.build_button.click()))
    wait_160(); finish_171()
    say(working and Path(results._paths[-1][2]).name == 'next.grim' and len(table_171(results.table)) == 7 and not results._last_result['errors'],
        f"a new build while it works: {Path(results_before).name} -> {Path(results._paths[-1][2]).name}, {len(table_171(results.table))} rows, {results.frequency.currentText()} GHz, {results.elevation.currentText()} deg")
    every()
    window._confirm_python_script_close = lambda *_: True
    panel._recipe_dirty = False
    working = soon(1., lambda: None)
    start = time.perf_counter()
    first = window.close()
    tries = 1
    while window.isVisible() and time.perf_counter() - start < 30:
        soon(.3, lambda: None)
        if window.isVisible():
            window.close(); tries += 1
    say(working and not window.isVisible(), f'closing GRIM while it works: the first try {"closes" if first else "waits"}, closed after {time.perf_counter() - start:.1f} s and {tries} tries')


def random_171(number):
    place, kept = built_171()
    frequencies, elevations = axes_171(kept)
    state, faults, texts_ = [2., 0., 'VV'], [], []
    choice_171(*state)
    angle = None
    for step in range(number):
        what = rng_171.choice(['frequency', 'elevation', 'polarization', 'quick', 'sector', 'range', 'mark', 'change', 'angle', 'theme', 'save', 'build'], p=[.14, .14, .08, .1, .1, .12, .1, .06, .06, .02, .06, .02])
        if what in ('frequency', 'elevation', 'polarization'):
            at = ['frequency', 'elevation', 'polarization'].index(what)
            state[at] = [frequencies, elevations, ['VV', 'HH', 'VH']][at][rng_171.integers([len(frequencies), len(elevations), 3][at])]
            choice_171(*state)
        elif what == 'quick':                                              # several choices before the page is ready
            for _ in range(rng_171.integers(2, 6)):
                at = int(rng_171.integers(2))
                state[at] = [frequencies, elevations][at][rng_171.integers(len([frequencies, elevations][at]))]
                combo = (results.frequency, results.elevation)[at]
                combo.setCurrentIndex(combo.findText('All') if state[at] is None else combo.findData(state[at]))
                if rng_171.random() < .5:
                    p.pump()
            finish_171()
        elif what == 'sector':
            results.sector.setCurrentIndex(int(rng_171.integers(results.sector.count())))
        elif what == 'range':
            start, stop = rng_171.uniform(-360, 720, 2)
            results.range_from.setValue(float(start)); results.range_to.setValue(float(stop))
            if not chosen_171(np.arange(360.)).any():
                results.sector.setCurrentIndex(0)
        elif what == 'mark':
            item = results.table.item(int(rng_171.integers(results.table.rowCount())), 0)
            item.setCheckState(Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked)
        elif what == 'change':
            results.show_difference.click()
        elif what == 'angle':
            angle = float(rng_171.integers(360)); results.choose_angle(angle)
        elif what == 'theme':
            window._apply_application_palette(str(rng_171.choice(['Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'])), persist=False)
        elif what == 'save' and NEW_171:
            path = place / f'random {step}.csv'
            p.files.append(str(path)); results.save_table.click(); p.pump()
            rows = list(csv_171.reader(path.read_text(encoding='utf-8-sig').splitlines()))
            if [row[:6] for row in rows[1:]] != [['' if text == '–' else text for text in row] for row in table_171(results.table)]:
                faults.append((step, what, 'the saved table'))
        elif what == 'build':
            made_171(place, 'whole.grim')
            state = [results.frequency.currentData(), results.elevation.currentData(), results.polarization.currentData()]
        p.pump()
        texts_.append(str(what))
        shown = [None if combo.currentText() == 'All' else combo.currentData() for combo in (results.frequency, results.elevation, results.polarization)]
        if shown != state:
            faults.append((step, what, f'the lists stand at {shown}, chosen {state}'))
        if not table_171(results.table) or all(row[1] == '–' for row in table_171(results.table)):
            faults.append((step, what, f'an empty table: {results.status.text()!r}, {results.range_from.value()} to {results.range_to.value()}'))
            continue
        faults += [(step, what, each) for each in faults_171(kept, *state)]
    for each in faults[:12]:
        print('      ', str(each)[:300])
    say(not faults, f'{number} random actions: {({name: texts_.count(name) for name in sorted(set(texts_))})}')


ALL_171 = dict(numbers=numbers_, sample=sample_, saved=saved_, beside=beside_, busy=busy_, large=large_, random=random_171)
window._confirm_python_script_close = lambda *_: True
for part_171 in mine_171:
    name_171, _, number_171 = part_171.partition('=')
    print(f'--- {part_171}')
    begun_171 = time.perf_counter()
    with p.step(part_171):
        ALL_171[name_171](*([int(number_171)] if number_171 else []))
    print(f'--- {part_171}: {time.perf_counter() - begun_171:.0f} s')
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:300], str(problem.get('trace', ''))[-900:])
print(f"=== {' '.join(mine_171)}: {wrong + len(p.problems)} WRONG")
panel._recipe_dirty = False
leave(1 if wrong or p.problems else 0)
