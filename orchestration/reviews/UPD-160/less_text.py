"""UPD-160 in the real window: with less text in the Assembly tab, is all that a user needs still said, and does each control still get found?

    PYTHONPATH=orchestration/checks python less_text.py CHECKOUT OUT FILES [PART ...]        SEED=…  PICTURES=folder

FILES is a folder that UPD-123/rocket_files.py has written.

page       Checks and options of the example rocket before and after the check, Advanced closed and open: every text that can be seen
rows       both tables against the plan that was checked, and a click on each row
lead       what is still missing, one thing after another: "Show me" brings the control that it is about into view
again      a CSV of points changed in another program: told, and read again with the button; also fewer points, a broken file, a file that is gone
mesh       the mesh exported again under the same name: what the 3-D view shows, and what helps
said       the texts of the bar and of the line below it through a check, a build, a canceled and a failed one, New vehicle and a saved vehicle
many=N     N points in the tables: how long it takes
random=N   N random actions; after each the texts, the buttons and the view have to fit the vehicle
low        Checks and options with everything open in low and narrow windows: nothing cut, each control can be scrolled into view
"""
import os
import sys
from pathlib import Path

mine_160 = sys.argv[4:] or ['page', 'rows', 'lead', 'again', 'mesh', 'said', 'many=3000', 'random=120']
sys.argv[4:] = ['none']
HERE_160 = Path(__file__).resolve().parent
__file__ = str(HERE_160.parent / 'UPD-154' / 'in_window.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_154 in mine_154:')[0], __file__, 'exec'), globals())
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QAbstractButton, QGroupBox, QLineEdit, QScrollArea, QTableWidget, QToolButton, QTreeWidget, QWidget
from GRIM_Backend.assembly.model import UNIT_SCALE_M

NEW = hasattr(panel, 'tolerance_section')           # the version with everything else under Advanced
print('the version with less text' if NEW else 'the version before')
EXAMPLE = ['rocket.stl', 'rocket.grim', 'fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv']
review_page = panel._part_scrolls['review']


def example_files(folder='the example'):
    place = D / folder
    place.mkdir(exist_ok=True)
    for name in EXAMPLE:
        shutil_154.copy(tree / 'GRIM_Backend/assembly/example' / name, place / name)
    return place


def example_vehicle(folder='the example'):
    place = example_files(folder)
    panel.clear_all(); settle()
    quiet_154(drop, [f'{folder}/{name}' for name in EXAMPLE])
    choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
    settle()
    return place


def texts(inside, *, all_=False):
    """What can be read in a widget, from top to bottom: the kind of control and its text."""
    found = []
    for each in inside.findChildren(QWidget):
        if not each.isVisibleTo(inside) or (not all_ and each.visibleRegion().isEmpty() and not isinstance(each, QLabel)):
            continue
        if isinstance(each, QLabel):
            text = each.text()
        elif isinstance(each, (QCheckBox, QPushButton, QToolButton)):
            text = f'[{each.text()}]'
        elif isinstance(each, QGroupBox):
            text = f'== {each.title()}' if each.title() else ''
        elif isinstance(each, QLineEdit):
            text = f'{{{each.text() or each.placeholderText()}}}'
        elif isinstance(each, QTableWidget):
            text = f'table of {each.rowCount()}: ' + ' | '.join(each.horizontalHeaderItem(at).text() for at in range(each.columnCount()) if not each.isColumnHidden(at))
        elif isinstance(each, QTreeWidget):
            text = f'tree of {each.topLevelItemCount()}'
        else:
            continue
        if text.strip('[]{} '):
            spot = each.mapTo(inside, QPoint(0, 0))
            found.append((spot.y(), spot.x(), ' '.join(text.split())))
    return [text for *_, text in sorted(found)]


def told_160(name, inside):
    lines = texts(inside)
    print(f'      {name}: {len(lines)} texts, {sum(len(line.split()) for line in lines)} words')
    for line in lines:
        print('         ', line[:300])


def wait_160(seconds=240):
    p.pump(lambda: not panel.job_is_running(), seconds, 'the panel')
    settle()


def check_160():
    """Check placements, wherever its button stands."""
    if NEW:
        panel.advanced_section.header.setChecked(True); p.pump()
    panel.preview_button.click()
    wait_160()


def closed_160():
    for section in sections_160():
        section.header.setChecked(False)
    p.pump()


def sections_160():
    names = ('advanced_section', 'tolerance_section', 'feature_selection_section', 'checks_section', 'record_notes_section', 'body_more_section',
             'readiness_section', 'model_scope_section', 'preview_guide', 'study_section')
    return [getattr(panel, name) for name in names if hasattr(panel, name)]


def in_view(widget):
    """Whether a control can be seen and used, as far as its height goes."""
    seen = widget.visibleRegion().boundingRect()
    return widget.isVisible() and widget.isEnabled() and seen.height() >= min(widget.height(), 14) and seen.width() > 20


def marked_160():
    """The placement that the 3-D view marks: where it is, in meters."""
    from GRIM_Backend.assembly.workspace import FEATURE_SELECTION_GROUP_KEY as key
    return np.asarray(space.scene_model.group(key).geometry, float) if key in space.scene_model.group_ids else None


# ---- the parts --------------------------------------------------------------

def page_():
    """What a user sees on the page."""
    example_vehicle()
    click(panel.review_button)
    told_160('before the check', review_page.widget())
    picture('1_not_checked')
    check_160()
    closed_160()
    told_160('after the check', review_page.widget())
    picture('2_checked')
    print('      the bar:', repr(panel.next_step_label.text()), '| below it:', repr(panel.status_label.text()) if panel.status_label.isVisible() else 'nothing')
    if NEW:
        panel.advanced_section.header.setChecked(True); p.pump()
        told_160('Advanced open', review_page.widget())
        picture('3_advanced')
        for name in ('checks_section', 'feature_selection_section', 'tolerance_section'):
            closed_160()
            panel.advanced_section.header.setChecked(True)
            section = getattr(panel, name)
            section.header.setChecked(True); p.pump()
            review_page.ensureWidgetVisible(section, 0, 0); p.pump()
            picture(f'4_{name}')
    closed_160()
    for name in list(APPLICATION_PALETTES):
        window._apply_application_palette(name, persist=False); p.pump()
        picture(f'5_{name.replace(" ", "_")}')
    window._apply_application_palette('Dark', persist=False); p.pump()
    click(panel.back_button)
    click_row(('body', '')); picture('6_body')
    click_row(('point', 'Fastener')); picture('7_point')
    told_160('the whole tab with a part selected', window.assembly_workspace)


def plan_rows():
    """My own reading of the checked plan: (kind, name, part, distance in the vehicle's units, normal error, seen from an angle)."""
    plan, scale, found = panel.model.prepared_plan, UNIT_SCALE_M[panel.coordinate_units.currentData()], []
    for kind, records, name, far in (('line', plan.line_records, 'line_id', 'max_skin_offset_m'), ('point', plan.point_records, 'placement_id', 'skin_offset_m')):
        for record in records:
            found.append((kind, str(record[name]), str(record['dataset_id']), float(record[far]) / scale, record.get('max_normal_error_deg'),
                          record.get('illuminated_requested_look_count')))
    return found


def rows_():
    place = example_vehicle()
    # only looks from above the horizon: the fasteners below the body are not seen by any
    click(panel.review_button)
    field_ = panel.study_fields['study_elevations_deg']
    if not NEW:
        panel.study_section.header.setChecked(True)
    field_.setText('30'); field_.editingFinished.emit(); settle()
    check_160()
    mine = plan_rows()
    table_ = panel.validation_qa_table
    unseen = [row for row in mine if row[5] == 0]
    print(f'      {len(mine)} placements, {len(unseen)} not seen from any angle: {[row[1] for row in unseen][:6]}')
    say(len(unseen) > 0, 'some copies below the body are not seen from 30 deg above')
    say(table_.rowCount() == len(mine), f'the table has a row for each: {table_.rowCount()}')
    if NEW:
        heads = [table_.horizontalHeaderItem(at).text() for at in range(table_.columnCount())]
        say(heads == ['Name', 'Part', 'Off the surface', 'Normal error', 'Result'], f'its columns: {heads}')
        wrong_ = []
        for at, (kind, name, part, off, turned_, looks_) in enumerate(mine):
            cells_ = [table_.item(at, column).text() for column in range(5)]
            far = float(cells_[2].split()[0])
            if (table_.item(at, 0).data(Qt.ItemDataRole.UserRole) != (kind, name) or abs(far - off) > 5.1e-6 or cells_[4] != ('Not seen' if looks_ == 0 else 'PASS')
                    or cells_[2].split()[1] != 'in' or name.casefold().replace('_', ' ') not in cells_[0].casefold().replace('_', ' ') + ' ' + name.casefold().replace('_', ' ')):
                wrong_.append((cells_, (kind, name, part, off, turned_, looks_)))
        print('      ', *([table_.item(at, column).text() for column in range(5)] for at in (0, len(mine) // 2, len(mine) - 1)), sep='\n          ')
        say(not wrong_, f'each row says what the plan says: {wrong_[:2]}')
        few = panel.problem_table
        say(few.isVisibleTo(review_page) and few.rowCount() == len(unseen) and all(few.item(at, 4).text() == 'Not seen from any angle' for at in range(few.rowCount())), f'the short table lists the {few.rowCount()} that no angle sees')
        closed_160()
        review_page.ensureWidgetVisible(few, 0, 0); p.pump()
        say(in_view(few), 'and can be seen with Advanced closed')
        picture('rows_not_seen')
        tables_ = (few, table_)
    else:
        tables_ = (table_,)
    places = {row[:2]: row for row in mine}
    for each in tables_:
        if NEW and each is table_:
            panel.advanced_section.header.setChecked(True); panel.checks_section.header.setChecked(True); p.pump()
        missed = []
        for at in range(each.rowCount()):
            item = each.item(at, 0)
            key = tuple(item.data(Qt.ItemDataRole.UserRole))
            review_page.ensureWidgetVisible(each, 0, 0)
            each.scrollToItem(item); p.pump()
            spot = each.visualItemRect(item).center()
            if each.viewport().visibleRegion().contains(spot):
                QTest.mouseClick(each.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, spot)
            else:
                each.cellClicked.emit(at, 0)
            p.pump()
            mark = marked_160()
            geometry = space._feature_instance_geometry[key]
            chosen = panel.spatial_feature_tree.currentItem()
            if mark is None or not np.allclose(np.ravel(mark)[:3], np.ravel(np.asarray(geometry, float))[:3]) or not chosen or panel.part_pages.currentWidget() is not review_page:
                missed.append((key, None if mark is None else np.ravel(mark)[:3], chosen and chosen.text(0)))
        say(not missed, f'a click on each of {each.rowCount()} rows marks its place in the view, and the page stays: {missed[:2]}')
    picture('rows_marked')
    panel.study_fields['study_elevations_deg'].setText(''); panel.study_fields['study_elevations_deg'].editingFinished.emit(); settle()
    if NEW:
        say(not panel.problem_table.isVisibleTo(review_page) and not panel.checks_section.isVisibleTo(review_page), 'after a change both tables are gone')
        say(panel.validation_qa_label.text() == 'Not checked since the last change.', panel.validation_qa_label.text())


def show_me(what, wanted, prepare=None):
    """From another page, with all sections closed, the button has to bring a control into view."""
    closed_160()
    other = ('body', '') if wanted is not panel.base_picker and not panel.body_more_section.isAncestorOf(wanted if isinstance(wanted, QWidget) else panel) else None
    keys_ = [part.key for part in panel.vehicle_parts()]
    click_row(other if other in keys_ and other else keys_[-1])
    if prepare:
        prepare()
    text = panel.next_step_label.text()
    if not (panel.next_step_action.isVisible() and panel.next_step_action.isEnabled()):
        say(False, f'{what}: no button beside {text!r}')
        return
    said = panel.next_step_action.text()
    click(panel.next_step_action)
    p.pump()
    from PySide6.QtWidgets import QApplication as Application
    popup = Application.activePopupWidget()
    if popup:
        popup.close(); p.pump()
    right = in_view(wanted)
    say(right, f'{what}: {text!r}, {said!r} shows {type(wanted).__name__} {wanted.objectName() or ""} (visible {wanted.isVisible()}, enabled {wanted.isEnabled()}, seen {wanted.visibleRegion().boundingRect().height()} px high)')
    picture('lead_' + ''.join(c if c.isalnum() else '_' for c in what))


def lead_():
    panel.clear_all(); settle()
    print('      an empty vehicle:', repr(panel.next_step_label.text()))
    if panel.next_step_action.isVisible():
        click(panel.next_step_action)
        say(in_view(panel.base_picker.edit), 'an empty vehicle: the response file of the body')
    place = example_vehicle()
    show = lambda control, text, done='': (control.setText(text), control.editingFinished.emit(), settle())
    # one thing wrong at a time, and right again
    show(panel.shadow_bias, 'abc')
    show_me('a shadow ray bias that is no number', panel.shadow_bias)
    show(panel.shadow_bias, '')
    for key, bad in (('study_frequencies_ghz', '7.77'), ('study_azimuths_deg', 'x'), ('study_elevations_deg', '0:10:0')):
        show(panel.study_fields[key], bad)
        print('      ', key, bad, '->', repr(panel.next_step_label.text()), '| build', panel.build_button.isEnabled())
        if panel.next_step_action.isVisible():
            show_me(f'{key} {bad}', panel.vehicle_feature_controls['point']['response'] if key == 'study_frequencies_ghz' else panel.study_fields[key])        # its file has no such frequency
        elif panel.build_button.isEnabled():                # found by the check
            panel.build_button.click(); wait_160()
            print('       a build then says:', repr(panel.next_step_label.text()), '|', repr(panel.status_label.text()))
        show(panel.study_fields[key], '')
    show(panel.body_turn, 'abc')
    show_me('a turn that is no number', panel.body_turn)
    show(panel.body_turn, '')
    kept = panel.output_picker.path()
    panel.output_picker.set_path(''); panel._output_path_changed(); settle()
    show_me('no name for the result', panel.output_picker.edit)
    panel.output_picker.set_path(str(place / 'rocket.grim')); panel._output_path_changed(); settle()
    show_me('the result under the name of an input', panel.output_picker.edit)
    panel.output_picker.set_path(kept); panel._output_path_changed(); settle()
    # a part without its response, and a response that is gone
    (place / 'seam.grim').rename(place / 'away.grim')
    panel._update_workflow_readiness(); p.pump()
    print('      a response that is gone:', repr(panel.next_step_label.text()))
    show_me('a response file that is gone', panel.vehicle_feature_controls['line']['response'])
    (place / 'away.grim').rename(place / 'seam.grim')
    panel._update_workflow_readiness(); p.pump()
    # points off the surface
    lines = (place / 'fastener.csv').read_text()
    (place / 'fastener.csv').write_text(lines.replace('3.0,13.0,0.0', '3.6,13.0,0.0'))
    panel.use_points('point', 'Fastener', str(place / 'fastener.csv')); settle()
    print('      a point off the surface:', repr(panel.next_step_label.text()))
    show_me('a point off the surface', panel.vehicle_feature_controls['point']['fix'])
    (place / 'fastener.csv').write_text(lines)
    panel.use_points('point', 'Fastener', str(place / 'fastener.csv')); settle()
    # what can change the result
    say(panel.next_step_label.text() == 'Ready to build.', f'all is right again: {panel.next_step_label.text()!r}')
    panel.shadow.click(); settle()
    (D / 'no holes').mkdir(exist_ok=True)
    check_160()
    print('      after a check:', repr(panel.next_step_label.text()), '| things', panel._things_to_check, '|', repr(panel.validation_warning_label.text()[:300]))
    if panel.next_step_action.isVisible():
        show_me('things to check', panel.validation_warning_label)
    panel.shadow.click(); settle()
    # the strict checks ask for a list to be read and accepted
    choose_profile(1)


def choose_profile(at):
    if not hasattr(panel, 'validation_profile'):        # UPD-167 took the strict checks out
        return
    box = panel.validation_profile
    names_ = [box.itemText(i) for i in range(box.count())]
    for i, name in enumerate(names_):
        box.setCurrentIndex(i); settle()
        print(f'      checks {name!r}: {panel.next_step_label.text()!r}; the section is called {getattr(panel, "tolerance_section", panel.advanced_section).header.text()!r}')
        if panel.next_step_action.isVisible():
            closed_160(); click(panel.next_step_action); p.pump()
            print('         Show me goes to', type(QApplication.focusWidget()).__name__, repr(getattr(QApplication.focusWidget(), 'text', lambda: '')()), 'in view:', bool(QApplication.focusWidget()) and in_view(QApplication.focusWidget()))
        if panel.preview_button.isEnabled():
            check_160()
            print(f'         checked: {panel.next_step_label.text()!r}, to accept: {panel.validation_warning_ack.isVisibleTo(review_page)}')
            if panel.validation_warning_ack.isVisibleTo(review_page):
                show_me(f'{name}: the list to accept', panel.validation_warning_ack)
                click(panel.validation_warning_ack)
                say(panel.build_button.isEnabled(), f'accepted: {panel.next_step_label.text()!r}')
    box.setCurrentIndex(at); settle()


def activate():
    """The window is used again after another program."""
    QApplication.sendEvent(panel, QEvent(QEvent.Type.WindowActivate)); p.pump(); settle()


def again_():
    place = example_vehicle()
    source, first = place / 'fastener.csv', (place / 'fastener.csv').read_text()
    rows = first.splitlines()
    wait = lambda: (time.sleep(.02), activate())

    def drawn():
        """The places of the fasteners in the view, in inches."""
        found = [np.asarray(space.scene_model.group(name).geometry, float).reshape(-1, 3) / .0254 for name in space.scene_model.group_ids if name.startswith('feature-assembly/points/')]
        return np.concatenate(found) if found else np.zeros((0, 3))

    def wanted(text):
        return np.array([[float(v) for v in line.split(',')[-3:]] for line in text.splitlines()[1:] if line.strip()])

    def same(text):
        a, b = drawn(), wanted(text)
        return a.shape == b.shape and np.allclose(a[np.lexsort(a.T)], b[np.lexsort(b.T)], atol=1e-3)

    say(same(first), 'the view shows the points of the CSV')
    def by_button():
        """The button in the bar, and then the one on the part's page that it leads to."""
        said = [panel.next_step_action.text()]
        click(panel.next_step_action); settle()
        fix = panel.vehicle_feature_controls['point']['fix']
        if fix.isVisible() and fix.isEnabled() and 'again' in panel.next_step_label.text():
            said.append(fix.text())
            click(fix); settle()
        return ' then '.join(said)

    # moved along the body, one fewer, one more: each time told, and right after a click
    for what, text in (('moved', '\n'.join([rows[0], *(line.replace(',13.0,', ',14.0,') for line in rows[1:])])),
                       ('fewer', '\n'.join(rows[:6])), ('all again', first)):
        source.write_text(text + '\n'); wait()
        before = panel.next_step_label.text()
        say('again' in before and not panel.build_button.isEnabled(), f'{what}: {before!r}, {panel.next_step_action.text()!r}')
        print('       pressed:', by_button())
        say(same(text) and panel.next_step_label.text() == 'Ready to build.', f'{what}: read again, {len(drawn())} points in the view, {panel.next_step_label.text()!r}, below: {panel.status_label.text()!r}')
    # broken and gone
    for what, act in (('broken', lambda: source.write_text('x,y\n1,2\n')), ('gone', source.unlink)):
        act(); wait()
        before = panel.next_step_label.text()
        print(f'      {what}: {before!r}, {panel.next_step_action.text()!r} {panel.next_step_action.isVisible()}, build {panel.build_button.isEnabled()}')
        if panel.next_step_action.isVisible():
            print('       pressed:', by_button())
            say(bool(panel.status_label.text()), f'{what}: {panel.next_step_label.text()!r}, below: {panel.status_label.text()!r}')
        source.write_text(first); wait()
        if panel.next_step_label.text() != 'Ready to build.':
            print('       there again:', repr(panel.next_step_label.text()), 'pressed:', by_button())
        say(panel.next_step_label.text() == 'Ready to build.' and same(first), f'{what}, and there again: {panel.next_step_label.text()!r}')
    # GRIM's own file of the points: only another program would touch it, but the bar still knows
    own = Path(panel.model.values.point_locations_csv)
    text = own.read_text()
    time.sleep(.02); own.write_text(text + '\n'); panel._update_workflow_readiness(); p.pump()
    print('      its own file touched:', repr(panel.next_step_label.text()), repr(panel.next_step_action.text()))
    if panel.next_step_action.isVisible():
        if NEW:
            click(panel.next_step_action); settle()
        else:
            panel.scan_button.click(); settle()
        say(panel.next_step_label.text() == 'Ready to build.', f'and read again: {panel.next_step_label.text()!r}, below: {panel.status_label.text()!r}')


def body_drawn():
    group = space.scene_model.group('feature-assembly/body')
    points = np.asarray(group.geometry, float).reshape(-1, 3) / .0254
    return tuple(np.round(points.max(0) - points.min(0), 2))


def mesh_():
    place = example_vehicle()
    before = body_drawn()
    from GRIM_Backend.geometry.surface import read_surface_mesh
    source = place / 'rocket.stl'
    data = source.read_bytes()
    count = int(np.frombuffer(data[80:84], '<u4')[0])
    rows = np.frombuffer(data[84:], np.dtype([('normal', '<f4', 3), ('corners', '<f4', (3, 3)), ('more', '<u2')]), count).copy()
    rows['corners'][:, :, 1] *= 1.25                                  # a quarter longer
    time.sleep(.02); source.write_bytes(data[:84] + rows.tobytes())
    activate()
    print(f'      the body was {before} in, the mesh is a quarter longer now; back in the window it is drawn {body_drawn()}, next step {panel.next_step_label.text()!r}, size told: {panel.surface_dimensions_label.text()!r}')
    by_itself = body_drawn() != before
    say(by_itself or not NEW, 'the view shows the new mesh by itself' if by_itself else 'the view still shows the mesh of before, and nothing says so')
    if hasattr(panel, 'input_preview_button'):
        click(panel.review_button); click(panel.input_preview_button); settle()
        say(body_drawn() != before, f'Redraw shows the new mesh: {body_drawn()}')
        return
    ways = {}
    # the same file chosen once more with Browse…
    p.files.append(str(source))
    click_row(('body', ''))
    button_ = next(each for each in panel.surface_picker.findChildren(QAbstractButton) if 'rowse' in each.text())
    click(button_); settle()
    ways['Browse… and the same file'] = body_drawn() != before
    if body_drawn() == before:
        quiet_154(drop, ['the example/rocket.stl']); settle()
        ways['the file dropped again'] = body_drawn() != before
    if body_drawn() == before:
        panel.mesh_normals.setChecked(True); settle(); panel.mesh_normals.setChecked(False); settle()
        ways['Show mesh normals'] = body_drawn() != before
    if body_drawn() == before:
        check_160()
        ways['Check placements'] = body_drawn() != before
        print('       it says', repr(panel.next_step_label.text()), repr(panel.status_label.text()))
    print('      ', ways)
    say(any(ways.values()), 'one of these shows the new mesh')


def line_160(when):
    text = panel.status_label.text() if panel.status_label.isVisible() else ''
    view_ = getattr(space, 'lbl_status', None)
    print(f'      {when}: bar {panel.next_step_label.text()!r}{" [" + panel.next_step_action.text() + "]" if panel.next_step_action.isVisible() else ""}; below {text!r}; under the view {view_.text()[:120] if view_ and view_.isVisible() else ""!r}; badge {space.scene_canvas.preview_stage}')
    return text


def said_():
    place = example_vehicle()
    line_160('the example dropped')
    panel.preview_button.click()
    line_160('while it checks')
    wait_160(); line_160('checked')
    if panel.validation_warning_ack.isVisibleTo(review_page):
        panel.validation_warning_ack.click()
    panel.build_button.click(); line_160('while it builds')
    wait_160(); after = line_160('built')
    panel.study_fields['study_azimuths_deg'].setText('0:90:10'); panel.study_fields['study_azimuths_deg'].editingFinished.emit(); settle()
    line_160('fewer azimuths')
    panel.preview_button.click(); p.pump()
    if panel.cancel_operation_button.isVisible():
        click(panel.cancel_operation_button)
        line_160('canceling')
    wait_160(); line_160('canceled')
    say('ancel' in panel.status_label.text() or panel.next_step_label.text().startswith('Placements checked'), 'a canceled check says so')
    # a build that fails: the folder of the result is gone
    panel.output_picker.set_path(str(D / 'not there' / 'x.grim')); panel._output_path_changed(); settle()
    line_160('a folder that is not there')
    if panel.build_button.isEnabled():
        panel.build_button.click(); wait_160(); line_160('built there')
    panel.output_picker.set_path(str(place / 'out.grim')); panel._output_path_changed(); settle()
    # a response that is broken
    whole = (place / 'fastener.grim').read_bytes()
    (place / 'fastener.grim').write_bytes(whole[:200]); panel._update_workflow_readiness(); p.pump()
    line_160('a broken response')
    if panel.build_button.isEnabled():
        panel.build_button.click(); wait_160(); failed = line_160('built with it')
        say(bool(failed) or 'left' in panel.next_step_label.text(), 'a broken response is told')
    (place / 'fastener.grim').write_bytes(whole); panel._update_workflow_readiness(); settle()
    # a broken mesh: the view says why it cannot draw
    mesh = (place / 'rocket.stl').read_bytes()
    broken = place / 'broken.stl'; broken.write_bytes(mesh[:500])
    browse(panel.surface_picker, 'the example/broken.stl'); settle()
    line_160('a broken mesh')
    say('broken.stl' in panel.status_label.text() + space.lbl_status.text() + panel.next_step_label.text() or bool(panel.status_label.text()), f'a broken mesh is told')
    browse(panel.surface_picker, 'the example/rocket.stl'); choose(panel.surface_units, 'inches'); settle()
    line_160('the right mesh again')
    if NEW:
        say(not space.lbl_status.isVisible(), 'and the line under the view is gone')
    kept = D / 'said.assembly.json'
    panel.save_recipe_path(kept); line_160('saved')
    panel.clear_all(); settle(); line_160('New vehicle')
    panel.load_recipe_path(kept); line_160('opened, before the view is drawn'); settle(); line_160('opened')
    # everything switched off
    for part in panel.vehicle_parts()[1:]:
        at = [each.key for each in panel.vehicle_parts()].index(part.key)
        box = panel.parts_table.cellWidget(at, 0)
        box = box if isinstance(box, QCheckBox) else (box.findChild(QCheckBox) if box else None)
        if box:
            box.click()
        else:
            item = panel.parts_table.item(at, 0); item.setCheckState(Qt.CheckState.Unchecked)
        settle()
    line_160('every part switched off')
    print('      what the tab says by itself about the body alone:', repr(panel.next_step_label.text()))


def many_(number):
    place = example_vehicle()
    around, along = 40, max(1, number // 40)
    rows = ['x,y,z']
    for k in range(along):
        for i in range(around):
            angle = 2 * np.pi * i / around
            rows.append(f'{3 * np.cos(angle):.4f},{-10 + 23 * k / along:.4f},{3 * np.sin(angle):.4f}')
    (place / 'many.csv').write_text('\n'.join(rows) + '\n')
    begun = time.perf_counter()
    panel.use_points('point', 'Fastener', str(place / 'many.csv')); settle()
    print(f'      {len(rows) - 1} points read and drawn in {time.perf_counter() - begun:.1f} s; {panel.next_step_label.text()!r}')
    panel.study_fields['study_elevations_deg'].setText('30'); panel.study_fields['study_azimuths_deg'].setText('0:90:30'); panel.study_fields['study_azimuths_deg'].editingFinished.emit(); settle()
    stood, last = [0.], [time.perf_counter()]

    def beat():
        now = time.perf_counter(); stood[0] = max(stood[0], now - last[0]); last[0] = now
    from PySide6.QtCore import QTimer as Timer
    clock = Timer(); clock.timeout.connect(beat); clock.start(5)
    begun = last[0] = time.perf_counter()
    check_160()
    clock.stop()
    print(f'      checked in {time.perf_counter() - begun:.1f} s, the window stood still for {stood[0]:.2f} s at most; {panel.next_step_label.text()!r} {panel.status_label.text()!r}')
    tables_ = [panel.validation_qa_table] + ([panel.problem_table] if NEW else [])
    print('      rows:', [each.rowCount() for each in tables_], 'heights:', [each.height() for each in tables_])
    if NEW:
        panel.checks_section.header.setChecked(True)
    begun = time.perf_counter(); p.pump(); window.grab()
    print(f'      the open table is drawn in {time.perf_counter() - begun:.2f} s')
    say(panel.validation_qa_table.rowCount() >= number * .9 and stood[0] < 3., f'{panel.validation_qa_table.rowCount()} rows')


def fits_160():
    """What must hold after every action."""
    bar, busy = panel.next_step_label.text(), panel.job_is_running()
    wrong_ = []
    if busy:
        return ['still busy']
    ready = panel.build_button.isEnabled()
    if ready != bar.startswith(('Ready to build', 'Placements checked', 'Done')):
        wrong_.append(f'build {ready}, but the bar says {bar!r}')
    if panel.next_step_action.isVisible() == (bar.startswith(('Ready to build', 'Placements checked. Ready to build', 'Done')) and ' to check' not in bar):
        wrong_.append(f'the button {panel.next_step_action.isVisible()} beside {bar!r}')
    checked = panel._validated_plan_current
    label = panel.validation_qa_label.text()
    if checked != label.startswith('✓'):
        wrong_.append(f'checked {checked}, but the page says {label!r}')
    if NEW:
        count = panel.validation_qa_table.rowCount()
        if bool(count) != panel.checks_section.isVisibleTo(review_page.widget()) and panel.advanced_section.header.isChecked():
            wrong_.append(f'{count} rows, but the section is {"" if panel.checks_section.isVisibleTo(review_page.widget()) else "not "}there')
        if checked and count != len(plan_rows()):
            wrong_.append(f'{count} rows for {len(plan_rows())} placements')
        if not checked and count:
            wrong_.append(f'{count} rows although nothing is checked')
        if space.lbl_status.isVisible():
            wrong_.append(f'under the view: {space.lbl_status.text()!r}')
    # the view shows the points and lines in use, unless their eye is closed
    want = {('point', name) for name in panel.model.enabled_point_placement_ids or ()} | {('line', name) for name in panel.model.enabled_line_ids or ()}
    if {key for key in space._feature_instance_geometry} != want:
        wrong_.append(f'the view has {len(space._feature_instance_geometry)} placements, the vehicle {len(want)}')
    if space.scene_canvas.preview_stage == 'stale':
        wrong_.append('the view is told to be out of date')
    return wrong_


def low_():
    """Every section open at the sizes of small screens. A text may only be cut where the user chose it (names of files)."""
    example_vehicle(); check_160()
    for size in ((1920, 1000), (1366, 700), (1280, 650), (1110, 650)):
        window.resize(*size); settle()
        if not panel.back_button.isVisible():
            click(panel.review_button)
        for section in (panel.advanced_section, *sections_160()):
            if section.isVisibleTo(review_page.widget()) and not section.header.isChecked():
                section.header.setChecked(True); p.pump()
        settle()
        across = review_page.horizontalScrollBar().maximum()
        cut, hidden, count = [], [], 0
        for each in review_page.widget().findChildren(QWidget):
            if not each.isVisibleTo(review_page.widget()) or not each.width():
                continue
            if isinstance(each, (QPushButton, QToolButton, QCheckBox)) and each.text():
                need = each.sizeHint().width()
            elif isinstance(each, QLabel) and each.text() and not each.wordWrap():
                need = each.fontMetrics().horizontalAdvance(each.text())
            elif isinstance(each, QLabel) and each.text():
                need = 0 if each.height() >= each.heightForWidth(each.width()) else 9999
            elif isinstance(each, (QLineEdit, QTableWidget, QTreeWidget)):
                need = 0
            else:
                continue
            count += 1
            if need > each.width():
                cut.append((type(each).__name__, getattr(each, 'text', str)()[:50], need, each.width()))
            outer = each.parentWidget()
            while outer is not None:                            # in a low window the left side as a whole scrolls, too
                if isinstance(outer, QScrollArea):
                    outer.ensureWidgetVisible(each, 0, 0); p.pump()
                outer = outer.parentWidget()
            if each.visibleRegion().isEmpty():
                hidden.append((type(each).__name__, getattr(each, 'text', str)()[:50]))
        review_page.verticalScrollBar().setValue(0); p.pump()
        fits = window.width() <= max(size[0], 1130) and window.height() <= max(size[1], 654)   # on Windows 11 the window gets no smaller
        say(fits and not across and not cut and not hidden, f'{size[0]} x {size[1]}: the window is {window.width()} x {window.height()}, {count} controls and texts, page {review_page.viewport().height()} of {review_page.widget().height()} px high; '
            f'to scroll sideways {across} px; cut {cut}; never in view {hidden}')
        picture(f'8_{size[0]}x{size[1]}_top')
        review_page.verticalScrollBar().setValue(review_page.verticalScrollBar().maximum()); p.pump()
        picture(f'8_{size[0]}x{size[1]}_end')


def random_160(number):
    chance = random.Random(int(os.environ.get('SEED', '1')))
    place = example_vehicle()
    first = {name: (place / name).read_bytes() for name in EXAMPLE}
    kept = D / 'random160.assembly.json'
    panel.save_recipe_path(kept)
    faults, done = [], {}
    for turn in range(number):
        what = chance.choice(['row', 'checks', 'section', 'study', 'use', 'single', 'check', 'build', 'csv', 'units', 'shadow', 'undo', 'open', 'new', 'show', 'line', 'tolerance', 'cancel'])
        try:
            if what == 'row':
                click_row(chance.choice([part.key for part in panel.vehicle_parts()]))
            elif what == 'checks':
                click(panel.review_button)
            elif what == 'section':
                chance.choice(sections_160()).header.click()
            elif what == 'study':
                key, good = chance.choice([('study_frequencies_ghz', ['2', '3', '2, 3', '']), ('study_azimuths_deg', ['0:90:10', '0, 5, 7', '']), ('study_elevations_deg', ['30', '0:30:15', ''])])
                control = panel.study_fields[key]
                control.setText(chance.choice(good + ['9.99', 'x'])); control.editingFinished.emit()
            elif what == 'use':
                keys_ = [part.key for part in panel.vehicle_parts()][1:]
                if not keys_:
                    continue
                table_ = panel.parts_table
                at = [part.key for part in panel.vehicle_parts()].index(chance.choice(keys_))
                box = table_.cellWidget(at, 0)
                box = box if isinstance(box, QCheckBox) else (box.findChild(QCheckBox) if box else None)
                if box:
                    box.click()
                else:
                    item = table_.item(at, 0)
                    item.setCheckState(Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked)
            elif what == 'single':
                tree_ = panel.spatial_feature_tree
                items = [tree_.topLevelItem(i).child(j) for i in range(tree_.topLevelItemCount()) for j in range(tree_.topLevelItem(i).childCount())]
                items = [each for each in items if each.childCount() == 0 and each.flags() & Qt.ItemFlag.ItemIsUserCheckable]
                if not items:
                    continue
                item = chance.choice(items)
                item.setCheckState(tree_._USE_COLUMN, Qt.CheckState.Unchecked if item.checkState(tree_._USE_COLUMN) == Qt.CheckState.Checked else Qt.CheckState.Checked)
            elif what == 'check':
                if not panel.preview_button.isEnabled():
                    continue
                panel.preview_button.click()
            elif what == 'build':
                if not panel.build_button.isEnabled():
                    continue
                panel.build_button.click()
            elif what == 'csv':
                rows = first['fastener.csv'].decode().splitlines()
                (place / 'fastener.csv').write_text('\n'.join(rows[:chance.randint(2, len(rows))]) + '\n')
                time.sleep(.01); activate()
                if panel.next_step_action.isVisible() and 'again' in panel.next_step_label.text():
                    click(panel.next_step_action); settle()
                    fix = panel.vehicle_feature_controls['point']['fix']
                    if fix.isVisible() and fix.isEnabled():
                        click(fix)
            elif what == 'units':
                continue
            elif what == 'shadow':
                panel.shadow.click()
            elif what == 'undo' or what == 'open':
                (place / 'fastener.csv').write_bytes(first['fastener.csv'])
                panel.load_recipe_path(kept); settle(); activate()
            elif what == 'new':
                if chance.random() < .7:
                    continue
                panel.clear_all(); settle(); faults += [(turn, what, each) for each in fits_160()]
                panel.load_recipe_path(kept)
            elif what == 'show':
                if not (panel.next_step_action.isVisible() and panel.next_step_action.isEnabled()):
                    continue
                click(panel.next_step_action)
                from PySide6.QtWidgets import QApplication as Application
                if Application.activePopupWidget():
                    Application.activePopupWidget().close()
                focus = Application.focusWidget() or window.focusWidget()           # none has the keyboard while another window is in front
                if focus is None or not in_view(focus):
                    faults.append((turn, what, f'{panel.next_step_label.text()!r} leads to {type(focus).__name__}, not in view'))
            elif what == 'line':
                table_ = panel.problem_table if NEW and panel.problem_table.rowCount() else panel.validation_qa_table
                if not table_.rowCount():
                    continue
                table_.cellClicked.emit(chance.randrange(table_.rowCount()), 0)
            elif what == 'tolerance':
                chance.choice([panel.normal_tol, panel.phase_tol]).setValue(chance.choice([5., 10., 15., 20.]))
            elif what == 'cancel':
                if not panel.preview_button.isEnabled():
                    continue
                panel.preview_button.click(); QApplication.processEvents()
                if panel.cancel_operation_button.isEnabled():
                    panel.cancel_operation_button.click()
        except RuntimeError as problem:
            faults.append((turn, what, str(problem)[:200]))
        wait_160()
        done[what] = done.get(what, 0) + 1
        if 'Study samples must be' not in panel.next_step_label.text():          # while an entry can't be read, the last check and the view stay as they were
            faults += [(turn, what, each) for each in fits_160()]
        if len(faults) > 12:
            break
    print('      done:', done)
    for each in faults[:12]:
        print('      ', each)
    say(not faults, f'{sum(done.values())} random actions, SEED={os.environ.get("SEED", "1")}: {len(faults)} faults')


ALL_160 = dict(page=page_, rows=rows_, lead=lead_, again=again_, mesh=mesh_, said=said_, many=many_, random=random_160, low=low_)
for part_160 in mine_160:
    name_160, _, count_160 = part_160.partition('=')
    begin_160 = time.perf_counter()
    with p.step(part_160):
        ALL_160[name_160](*([int(count_160)] if count_160 else []))
    print(f'--- {part_160}: {time.perf_counter() - begin_160:.0f} s', flush=True)
for problem in p.problems:
    wrong += 1
    print('PROBLEM', problem['where'], problem['error'], problem['trace'][-900:])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(bool(wrong))
