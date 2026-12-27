"""UPD-147: the list of single points and lines, with long names and underscores, in windows of several widths, in the real window.

    PYTHONPATH=orchestration/checks python plain_names.py CHECKOUT OUT FILES PICTURES

FILES is a folder that UPD-123/rocket_files.py has written.
Where the list is wide enough, each name is whole. Where it is not, the Use boxes stay in view and the tooltip has the whole name.
The search finds a name with spaces, with underscores and in capitals. A line that is unchecked there is left out of the vehicle.
"""
import sys
from pathlib import Path

HERE_147 = Path(__file__).resolve().parent
sys.argv[5:] = ['none']
__file__ = str(HERE_147.parent / 'UPD-142' / 'eyes.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_:')[0], __file__, 'exec'), globals())
from PySide6.QtWidgets import QPushButton, QTreeWidgetItemIterator

tree_ = panel.spatial_feature_tree
LONG = 'a_seam_along_the_whole_upper_side_of_the_avionics_bay_with_a_very_long_name'
(p.work / 'bay_seams.csv').write_text('line,x,y,z\n' + '\n'.join(f'{line},{x},{y},0.00000' for line, x in (('left_seam', -3.93701), ('right_seam', 3.93701)) for y in ('24.00000', '2.00000', '-20.00000')) + '\n')
(p.work / 'long.csv').write_text('line,x,y,z\n' + '\n'.join(f'{LONG},-3.93701,{y},0.00000' for y in ('-24.00000', '-30.00000')) + '\n')


def items():
    found, walk = [], QTreeWidgetItemIterator(tree_)
    while walk.value() is not None:
        found.append(walk.value())
        walk += 1
    return found


def shown_():
    return [item for item in items() if not item.isHidden() and all(not up.isHidden() and up.isExpanded() for up in parents(item))]


def parents(item):
    while item.parent() is not None:
        item = item.parent()
        yield item


def open_list(name):
    panel.show_part(*named(name))
    settle()
    button_ = next(each for each in panel.findChildren(QPushButton) if each.text() == 'Choose which\u2026' and each.isVisible())
    button_.click()
    settle()


def widths(what):
    for theme in 'Dark', 'Windows Classic':
        window._apply_application_palette(theme, persist=False)
        for width in 1076, 1250, 1500, 1920:
            window.resize(width, 1000)
            settle()
            settle()
            header, use_ = tree_.header(), tree_._USE_COLUMN
            need, has, view = tree_.sizeHintForColumn(0), header.sectionSize(0), tree_.viewport().width()
            box_end = header.sectionViewportPosition(use_) + header.sectionSize(use_)
            room = view - header.sectionSize(use_) - header.minimumSectionSize()
            file_ = header.sectionSize(1) - tree_.sizeHintForColumn(1)
            tips = all(item.toolTip(0) == item.text(0) for item in items() if not item.childCount() or not item.child(0).childCount())
            cut = '' if has >= need else ' (the longest is cut, there is no more room)'
            say((has >= need or need > room) and box_end <= view and tips,
                f'{what}, {theme}, window {window.width()}: list {view}, names need {need} and have {has}{cut}, the Use boxes end at {box_end}, room beside the longest file name {file_}')
            window.grab().save(str(pictures / f'{what} {theme} {width}.png'))


with p.step('the list'):
    vehicle()
    add('line', 'bay seams', 'joint.grim', 'bay_seams.csv')
    open_list(next(part.key[1] for part in panel.vehicle_parts() if part.key[1].startswith('bay')))
    panel.spatial_feature_filter.clear()
    tree_.expandAll()
    widths('usual names')
    add('line', LONG.replace('_', ' '), 'joint.grim', 'long.csv')
    settle()
    print('  parts:', [part.label for part in panel.vehicle_parts()], flush=True)
    names = [part.key[1] for part in panel.vehicle_parts()]
    open_list(next(name for name in names if name.startswith('bay')))
    say(len({item.text(0) for item in shown_() if 'latch' in item.text(0)}) == 0 and any('bay seams (2)' == item.text(0) for item in shown_()),
        f'Choose which\u2026 of the bay seams shows only them: {[item.text(0) for item in shown_()]}, the search says {panel.spatial_feature_filter.text()!r}')
    for query in 'bay seams', 'bay_seams', 'BAY SEAMS', 'left seam', 'left_seam', 'avionics bay', 'no such name', 'joint.grim', '':
        panel.spatial_feature_filter.setText(query)
        settle()
        texts = [item.text(0) for item in shown_()]
        plain = query.lower().replace('_', ' ')
        groups = [item for item in shown_() if item.childCount() and not item.child(0).childCount()]      # the parts
        say(all(plain in (item.text(0) + ' ' + item.text(1)).lower().replace('_', ' ') or any(plain in (item.child(n).text(0) + ' ' + item.child(n).text(1)).lower().replace('_', ' ') for n in range(item.childCount())) for item in groups)
            and (bool(groups) == (query != 'no such name')), f'search {query!r}: {texts}')
    all_texts = [item.text(0) for item in items()] + [item.toolTip(column) for item in items() for column in range(3)]
    say(not any(word in text for text in all_texts for word in ('dataset_id', '(s)', 'OPN-FRD', 'not mapped')), f'{len(all_texts)} texts and tooltips without technical words')
    tree_.expandAll()
    widths('a very long name')
    # One line left out.
    panel.spatial_feature_filter.setText('left seam')
    settle()
    before = next(part.placed for part in panel.vehicle_parts() if part.label == 'bay seams')
    leaf = next(item for item in items() if item.childCount() == 0 and 'left seam' in item.text(0))
    leaf.setCheckState(tree_._USE_COLUMN, Qt.CheckState.Unchecked)
    settle()
    after = next(part.placed for part in panel.vehicle_parts() if part.label == 'bay seams')
    say(before != after and '1' in after, f'left seam unchecked: {before!r} becomes {after!r}')
for problem in p.problems:
    say(False, f"{problem['where']}: {problem['error']}\n{problem.get('trace', '')}")
print(bad, 'WRONG', flush=True)
from probe_kit import leave
panel._recipe_dirty = False
leave(0)
