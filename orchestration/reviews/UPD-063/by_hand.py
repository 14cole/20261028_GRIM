"""The entries of the PO Solver tab, made the way a person makes them. Used by the other scripts here."""
from unittest import mock

from PySide6.QtWidgets import QFileDialog


def enter(page, key, text):
    """Samples of an axis, 'frequencies_ghz', 'azimuths_deg' or 'elevations_deg': a range as start:stop:step, or a list."""
    entry = page.axes[key]
    if ':' in text:
        for field, part in zip(entry.fields.values(), text.split(':')):
            field.setText(part)
    else:
        entry.list.setText(text)
    entry.mode.setCurrentIndex(int(':' in text))


def entered(page, key):
    entry = page.axes[key]
    return ':'.join(field.text() for field in entry.fields.values()) if entry.is_range() else entry.list.text()


def looks(page, *texts):
    """Frequencies, azimuths, elevations."""
    for key, text in zip(page.axes, texts):
        enter(page, key, text)


def coat(page, file, line=0):
    """Choose this material file, or metal for none, in one of the lines."""
    choice = page.materials.choice(list(page.materials.lines())[line])
    at = choice.count() - 1 if file else 0
    with mock.patch.object(QFileDialog, 'getOpenFileName', return_value=(str(file), '')):
        choice.setCurrentIndex(at); choice.activated.emit(at)


def coat_part(page, mesh):
    """Press "Coat only a part…" and choose this mesh."""
    with mock.patch.object(QFileDialog, 'getOpenFileName', return_value=(str(mesh), '')):
        page.part_button.click()
