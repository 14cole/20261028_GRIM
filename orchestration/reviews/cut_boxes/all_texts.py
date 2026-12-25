"""Which texts are cut anywhere in GRIM? Every box, button, label and field on every page of every tab, measured against its room.

    ../UPD-024_to_028/run.sh CHECKOUT ../cut_boxes/all_texts.py [THEME,THEME [WIDTHxHEIGHT,...]]

Boxes and fields whose text a person chooses (names of files) may be cut; these are listed on their own as "long texts".
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractButton, QAbstractSpinBox, QCheckBox, QComboBox, QGroupBox, QHeaderView, QLabel, QLineEdit, QRadioButton, QStackedWidget, QStyle,
                               QStyleOptionComboBox, QStyleOptionButton, QTabBar, QTabWidget, QToolButton)
from window import add, app, choose_rows, noise, open_window, settle

found, looked = {}, set()


def path_of(widget):
    names, parent = [], widget
    while parent is not None and len(names) < 3:
        parent = parent.parentWidget()
        if parent is not None and (isinstance(parent, QGroupBox) or type(parent).__name__[0] != 'Q'):
            names.append((parent.title() if isinstance(parent, QGroupBox) else '') or type(parent).__name__)
    return ' < '.join(names)


def cut(widget):
    """(text, needs, has) for each text of this widget that has too little room."""
    metrics = widget.fontMetrics()
    if isinstance(widget, QComboBox):
        option = QStyleOptionComboBox(); widget.initStyleOption(option)
        room = widget.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, widget).width()
        for row in range(widget.count()):
            need = metrics.horizontalAdvance(widget.itemText(row)) + (widget.iconSize().width() + 4 if not widget.itemIcon(row).isNull() else 0)
            if need > room:
                yield widget.itemText(row), need, room
    elif isinstance(widget, QAbstractSpinBox) or isinstance(widget, QLineEdit):
        line = widget.lineEdit() if isinstance(widget, QAbstractSpinBox) else widget
        texts = [line.text() or line.placeholderText()]
        room = line.contentsRect().width() - line.textMargins().left() - line.textMargins().right() - 2
        for text in texts:
            if metrics.horizontalAdvance(text) > room:
                yield text, metrics.horizontalAdvance(text), room
    elif isinstance(widget, QAbstractButton):
        hint = widget.sizeHint()
        if widget.text() and (hint.width() > widget.width() or hint.height() > widget.height() + 2):
            if not isinstance(widget, QToolButton) or widget.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonIconOnly:
                yield widget.text(), hint.width(), widget.width()
    elif isinstance(widget, QLabel):
        if widget.text() and not widget.wordWrap() and widget.textFormat() != Qt.TextFormat.RichText and widget.sizeHint().width() > widget.width():
            yield widget.text(), widget.sizeHint().width(), widget.width()
        elif widget.text() and widget.wordWrap() and widget.heightForWidth(widget.width()) > widget.height() + 1:
            yield widget.text(), f'{widget.heightForWidth(widget.width())} high', f'{widget.height()} high'
    elif isinstance(widget, QHeaderView) and widget.orientation() == Qt.Orientation.Horizontal and widget.model() is not None:
        for k in range(widget.count()):
            text = widget.model().headerData(k, Qt.Orientation.Horizontal)
            if text and not widget.isSectionHidden(k) and widget.sectionSizeHint(k) > widget.sectionSize(k):
                yield str(text), widget.sectionSizeHint(k), widget.sectionSize(k)


def look(window, where):
    for kind in (QComboBox, QAbstractSpinBox, QLineEdit, QAbstractButton, QLabel, QHeaderView):
        for widget in window.main_tabs.currentWidget().findChildren(kind):
            if not widget.isVisible() or widget.visibleRegion().isEmpty() or isinstance(widget.parentWidget(), (QAbstractSpinBox, QComboBox)):
                continue
            looked.add(id(widget))
            for text, need, room in cut(widget):
                key = (where[0], path_of(widget), type(widget).__name__, text)
                found.setdefault(key, []).append((where[1:], need, room))


def pages(window, where, depth=0):
    """Every page of the tab that is open."""
    look(window, where)
    tabs = [t for t in window.main_tabs.currentWidget().findChildren(QTabWidget) if t.isVisible() and t.count() > 1]
    for k, t in enumerate(tabs[:3]):
        before = t.currentIndex()
        for i in range(t.count()):
            t.setCurrentIndex(i); settle(window, .05)
            look(window, where)
        t.setCurrentIndex(before)


if __name__ == '__main__':
    themes = sys.argv[1].split(',') if len(sys.argv) > 1 and sys.argv[1] else ['Dark', 'Windows Classic']
    sizes = [tuple(map(int, size.split('x'))) for size in (sys.argv[2] if len(sys.argv) > 2 else '1550x900,1100x650,400x300').split(',')]
    window = open_window(1550, 900)
    for number in range(2):
        add(window, *noise(f'example {number + 1}', seed=number + 1))
    choose_rows(window, 0)
    for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
        listing.selectAll()
    settle(window, .2)
    actions = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
    for theme in themes:
        next(a for a in actions if a.text() == theme).trigger(); settle(window, .1)
        for size in sizes:
            window.resize(*size); settle(window, .1)
            for i in range(window.main_tabs.count()):
                window.main_tabs.setCurrentIndex(i); settle(window, .1)
                name = window.main_tabs.tabText(i)
                if name == 'Plotting':
                    for page in window._plot_contexts:
                        window._show_plot_workspace(page); settle(window, .05)
                        pages(window, (f'{name}, {page}', theme, f'{window.width()}x{window.height()}'))
                else:
                    pages(window, (name, theme, f'{window.width()}x{window.height()}'))
    print(f'{len(looked)} boxes, buttons, labels and fields looked at; {len(found)} texts are cut somewhere')
    for (tab, path, kind, text), places in sorted(found.items()):
        (theme, size), need, room = max(places, key=lambda p: (p[1] - p[2]) if isinstance(p[1], int) else 0)
        kinds = sorted({p[0][1] for p in places}, key=lambda s: -int(s.split('x')[0]))
        print(f'   {tab} | {path} | {kind} | {text[:70]!r} needs {need} px, has {room} | at {", ".join(kinds)} | {", ".join(sorted({p[0][0] for p in places}))}')
    sys.stdout.flush(); os._exit(0)
