"""Lines in the Assembly tab, for scripts that run on older and newer versions.

Until UPD-118 a placement CSV (15 columns) named the 2-D file of each line. Since UPD-119 a line is a CSV of its points and one 2-D file,
added in a window of its own, which also opens when such files are dropped on the tab. Here Add is pressed in that window when both files
are known, and Cancel otherwise.
"""
import csv
from pathlib import Path

from GRIM_Backend.assembly import panel as panel_module

try:
    from GRIM_Backend.assembly import part_dialogs as line_dialog
except ImportError:                                             # before UPD-123
    try:
        from GRIM_Backend.assembly import line_dialog
    except ImportError:                                         # before UPD-118
        line_dialog = None

BY_POINTS = 'line_csv_picker' not in Path(panel_module.__file__).read_text(encoding='utf-8')          # since UPD-119
asked, refused = [], []                                         # the 2-D files that each window showed; what kept Add from working


def _answer(dialog):
    asked.append([Path(picker.path()).name for picker in dialog.pickers.values()])
    if BY_POINTS and dialog.csv.path() and dialog.pickers['response'].path():
        dialog.accept()
        if not dialog.result():
            refused.append(dialog.problem.text())
    done = dialog.result(); dialog.deleteLater()
    return done


if line_dialog:
    line_dialog.LineDialog.exec = _answer


def files(placements):
    """The files to drop for the lines of a placement CSV: itself, or one CSV of points for each 2-D file, named like that and beside it."""
    placements = Path(placements)
    if not BY_POINTS:
        return [placements.name]
    points = {}
    with open(placements, newline='') as stream:
        for row in csv.DictReader(stream):
            line = points.setdefault(row['dataset_id'], {}).setdefault(row['line_id'], [])
            for end in '12':
                corner = [row[axis + end] for axis in 'xyz']
                if not line or line[-1] != corner:
                    line.append(corner)
    for name, lines in points.items():
        with open(placements.with_name(f'{name}.csv'), 'w', newline='') as stream:
            csv.writer(stream).writerows([['line', 'x', 'y', 'z'], *([line, *corner] for line, corners in lines.items() for corner in corners)])
    return [f'{name}.csv' for name in points]


def add(panel, placements, wait):
    """Put the lines of a placement CSV on the vehicle, each with the 2-D file of its name beside it."""
    for name in files(placements):
        path = Path(placements).with_name(name)
        if BY_POINTS:
            panel._add_line((str(path.with_suffix('.grim')),), str(path))
        else:
            panel.line_csv_picker.set_path(str(path)); panel.line_csv_picker.editing_finished.emit()
        wait()


def add_points(panel, placements, wait):
    """Put the points of a placement CSV on the vehicle. Since UPD-123 they are copies of a 3-D part: a CSV of their own for each response."""
    if not hasattr(panel, 'add_copies'):
        panel.point_csv_picker.set_path(str(placements)); panel.point_csv_picker.editing_finished.emit(); wait()
        return
    rows = {}
    with open(placements, newline='') as stream:
        for row in csv.DictReader(stream):
            rows.setdefault(row.pop('dataset_id'), []).append(row)
    for name, copies in rows.items():
        path = Path(placements).with_name(f'{name}_copies.csv')
        with open(path, 'w', newline='') as stream:
            writer = csv.DictWriter(stream, list(copies[0])); writer.writeheader(); writer.writerows(copies)
        panel.add_copies(str(path.with_name(f'{name}.grim')), str(path), name); wait()


def sources(panel):
    """The names of the CSV files that the vehicle has its lines from."""
    if BY_POINTS:
        return ', '.join(Path(each['path']).name for each in panel.model.values.line_sources.values())
    return Path(panel.line_csv_picker.path()).name
