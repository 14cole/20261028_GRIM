"""GHOST: which column titles and which boxes in the tables of the Geometry and Line Expansion pages have too little room? A hidden page is left out.

    ../UPD-024_to_028/run.sh CHECKOUT ../column_titles/look.py [WIDTHxHEIGHT,... [PICTURE_FOLDER]]

A coated body is loaded, so that every column of the table of segments has its boxes. Themes: all of GRIM's.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QFileDialog, QMessageBox, QStyle, QStyleOptionComboBox, QTabWidget, QTableWidget
from window import app, open_window, settle, work

GEO = Path(os.environ['TREE']) / 'tools/GHOST/studies/surface_waves/geometries/coated_pec_cylinder.geo'
sizes = [tuple(map(int, s.split('x'))) for s in (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else '400x300,1100x650,1280x660,1550x900').split(',')]
pictures = Path(sys.argv[2]) if len(sys.argv) > 2 else None


def room_of(box):
    option = QStyleOptionComboBox(); box.initStyleOption(option)
    return box.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, box).width()


def columns(table):
    """(title, needs, has, widest text shown in a box of this column, room of that box) for each column."""
    head = table.horizontalHeader()
    for k in range(table.columnCount()):
        boxes = [b for b in (table.cellWidget(r, k) for r in range(table.rowCount())) if isinstance(b, QComboBox)]
        worst = max(((b.fontMetrics().horizontalAdvance(b.currentText()) - room_of(b), b.currentText(), b.fontMetrics().horizontalAdvance(b.currentText()), room_of(b)) for b in boxes), default=None)
        yield table.horizontalHeaderItem(k).text(), head.sectionSizeHint(k), head.sectionSize(k), worst


if __name__ == '__main__':
    window = open_window(1550, 900)
    window.main_tabs.setCurrentIndex(next(i for i in range(window.main_tabs.count()) if window.main_tabs.tabText(i) == 'GHOST')); settle(window, .3)
    ghost = window.main_tabs.currentWidget()
    segments = next(t for t in ghost.findChildren(QTableWidget) if t.columnCount() == 6 and t.horizontalHeaderItem(3).text() == 'IBC/Resistance')
    page = segments.parentWidget()
    while type(page).__name__ != 'GeometryTab':
        page = page.parentWidget()
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(GEO), ''))
    QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok)
    page.load_geo(); settle(window, .5)
    sections = next(t for t in ghost.findChildren(QTableWidget) if t.columnCount() == 13)
    pages = next(t for t in ghost.findChildren(QTabWidget) if t.isAncestorOf(sections) and t.isAncestorOf(segments))
    lines = sections.parentWidget()
    while type(lines).__name__ != 'LineExpansionTab':
        lines = lines.parentWidget()
    for number in (0, 1):
        lines._append_row([str(GEO)] + ['0', f'{-12.3456 * number}', '0', '1250.75', '-0.125', '0', '0', '0', '1', '', '', ''])
    themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
    print('themes:', ', '.join(a.text() for a in themes), '| pages:', ', '.join(pages.tabText(i) for i in range(pages.count()) if pages.isTabVisible(i)))
    bad = {}

    def measure(what):
        for name, table in (('Geometry', segments), ('Line Expansion', sections)):
            place = next(i for i in range(pages.count()) if pages.widget(i).isAncestorOf(table))
            if not pages.isTabVisible(place):
                continue
            pages.setCurrentIndex(place); settle(window, .15)
            rows = list(columns(table))
            cuts = [f'{t!r} needs {n}, has {h}' for t, n, h, _ in rows if n > h]
            small = [f'box {w[1]!r} needs {w[2]}, has {w[3]}' for *_, w in rows if w and w[0] > 0]
            print(f'{what:30} {window.width()}x{window.height()} {name:14} table {table.viewport().width():4}: ' + ('; '.join(cuts) or 'all titles whole') + (' | ' + '; '.join(small) if small else '')
                  + f' | widths {" ".join(str(h) for _, _, h, _ in rows)}' + (', scrolls sideways' if table.horizontalScrollBar().maximum() else ''))
            for t, n, h, _ in rows:
                if n > h:
                    bad.setdefault((name, t), []).append(n - h)
            if pictures:
                pictures.mkdir(parents=True, exist_ok=True)
                window.grab().save(str(pictures / f'{what}_{window.width()}_{name}.png'.replace(' ', '_').replace(',', '')))

    for theme in themes:
        theme.trigger(); settle(window, .2)
        for size in sizes:
            window.resize(*size); measure(theme.text())
    window.resize(1100, 650); settle(window, .2)
    for theme in themes:                       # the theme changes and the window keeps its size
        theme.trigger(); settle(window, .3); measure(theme.text() + ', same size')
    GEO = GEO.parents[3] / 'ghost_backend/airfoil.geo'      # more rows than the table can show: a scroll bar takes some of the width
    page.load_geo(); settle(window, .5); measure('19 segments')
    print('ALL TITLES WHOLE' if not bad else 'CUT: ' + '; '.join(f'{n}, {t!r} in {len(v)} views, by up to {max(v)} px' for (n, t), v in bad.items()))
    sys.stdout.flush(); os._exit(0)
