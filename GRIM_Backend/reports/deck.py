"""Report deck: finished plot sections and figures exported as one file."""
from __future__ import annotations

import weakref
from dataclasses import dataclass, replace
from pathlib import Path

from GRIM_Backend.reports.report import (
    PresentationPlan, combine_plans, plan_figure_slide, prefix_plot_ids,
)


@dataclass(frozen=True)
class DeckSection:
    """Slides fixed when they were added, and the data they came from."""

    key: int
    label: str
    plan: PresentationPlan
    warnings: tuple[str, ...] = ()
    sources: tuple[tuple[str, str, weakref.ref], ...] = ()
    drawn: bool = False     # A figure of the Plotting tab, whose data can be older than the section.

    def is_outdated(self, catalog):
        return any(
            dataset_id not in catalog
            or name and catalog[dataset_id].name != name     # A figure can show a dataset without a name.
            or catalog[dataset_id].grid is not grid()
            for dataset_id, name, grid in self.sources
        )


class ReportDeckMixin:
    """Deck list and actions of the PPT workspace."""

    def _build_deck_controls(self, layout, list_type):
        from PySide6.QtWidgets import QGroupBox, QHBoxLayout, QLabel, QMenu, QPushButton, QVBoxLayout
        self._deck = {}
        self._next_deck_key = 1
        self._exported_decks = {}       # The keys of the sections in each exported file or folder, in its order.
        self._preview_is_deck = False
        group = QGroupBox('4  Deck with several plot types')
        body = QVBoxLayout(group)
        help_label = QLabel(
            'Add to deck keeps the current plots as a section under the current Slide title. '
            'Change the settings and add more, then export every section as one report. '
            'Drag sections to reorder them.')
        help_label.setWordWrap(True)
        body.addWidget(help_label)
        self.deck_list = list_type(group)
        self.deck_list.setObjectName('pptDeckSections')
        self.deck_list.setMinimumHeight(84)
        self.deck_list.setAlternatingRowColors(True)
        body.addWidget(self.deck_list)
        row = QHBoxLayout()
        self.add_figure_button = QPushButton('Add Plotting figure')
        self.add_figure_button.setToolTip(
            'Add the figure last drawn in the Plotting tab, such as a waterfall, delta map, range '
            'plot, or ISAR image, as one full-size slide.')
        self._figure_menu = QMenu(self.add_figure_button)
        self._figure_menu.aboutToShow.connect(self._fill_figure_menu)
        self.add_figure_button.setMenu(self._figure_menu)
        self.remove_section_button = QPushButton('Remove')
        row.addWidget(self.add_figure_button)
        row.addStretch(1)
        row.addWidget(self.remove_section_button)
        body.addLayout(row)
        self.deck_summary_label = QLabel('')
        self.deck_summary_label.setWordWrap(True)
        body.addWidget(self.deck_summary_label)
        layout.addWidget(group)

    def _build_deck_actions(self, action_bar):
        from PySide6.QtWidgets import QPushButton
        self.add_to_deck_button = QPushButton('Add to deck', self)
        self.add_to_deck_button.setToolTip('Keep the current plots as a deck section.')
        self.preview_deck_button = QPushButton('Preview deck', self)
        self.preview_deck_button.setToolTip('Show every deck section. Export then writes the whole deck.')
        action_bar.addWidget(self.add_to_deck_button)
        action_bar.addWidget(self.preview_deck_button)

    def _connect_deck_signals(self):
        self.add_to_deck_button.clicked.connect(lambda: self.add_plots_to_deck())
        self.preview_deck_button.clicked.connect(lambda: self.preview_deck())
        self.remove_section_button.clicked.connect(lambda: self.remove_selected_sections())
        self.deck_list.order_changed.connect(self._deck_changed)
        self.deck_list.itemSelectionChanged.connect(self._update_deck_controls)
        self.deck_list.itemDoubleClicked.connect(lambda item: self.preview_deck(self._item_key(item)))
        self._update_deck_controls()

    # -- contents ----------------------------------------------------------
    @staticmethod
    def _item_key(item):
        from PySide6.QtCore import Qt
        return item.data(Qt.ItemDataRole.UserRole)

    def deck_sections(self):
        """Return the sections in their listed order."""
        return tuple(self._deck[self._item_key(self.deck_list.item(row))]
                     for row in range(self.deck_list.count()))

    def _deck_keys(self):
        return tuple(section.key for section in self.deck_sections())

    def has_unexported_deck(self):
        """Whether the deck holds slides, but no export holds them as they are now.

        A later export can have replaced the file with the deck. Changed
        datasets don't count: the slides stay as they are, so another export
        would write the same.
        """
        keys = self._deck_keys()
        return bool(keys) and keys not in self._exported_decks.values()

    def _remember_export(self, path):
        """Called while the worker of a successful export is still there."""
        self._exported_decks[Path(path).expanduser().resolve()] = getattr(self._worker, 'deck', None) or ()

    def request_close(self, parent=None):
        """Ask what to do with a deck that isn't exported. Return whether GRIM may close."""
        if not self.has_unexported_deck():
            return True
        from PySide6.QtWidgets import QMessageBox
        question = QMessageBox(parent or self)
        question.setIcon(QMessageBox.Icon.Warning)
        question.setWindowTitle('Unexported PPT Deck')
        question.setText(f'{self._describe_unexported_deck()} The deck is lost when GRIM closes. Export it first?')
        export = question.addButton('Export deck', QMessageBox.ButtonRole.AcceptRole)
        close = question.addButton('Close without exporting', QMessageBox.ButtonRole.DestructiveRole)
        question.addButton(QMessageBox.StandardButton.Cancel)
        question.setDefaultButton(export)
        question.exec()
        answer = question.clickedButton()
        return answer == close or answer == export and self._export_deck_and_wait(parent)

    def _describe_unexported_deck(self):
        slides = {section.key: len(section.plan.slides) for section in self.deck_sections()}
        exported = set().union(*self._exported_decks.values())
        count, new = sum(slides.values()), sum(slides[key] for key in slides.keys() - exported)
        missing = f'{"is" if new == 1 else "are"} not in any exported file.'
        if new == count:
            return f'The PPT deck holds {count} slide{"s" if count > 1 else ""} that {missing}'
        if new:
            return f'{new} of the {count} slides in the PPT deck {missing}'
        return f'The PPT deck with {count} slide{"s" if count > 1 else ""} has changed since it was exported.'

    def _export_deck_and_wait(self, parent=None):
        """Export the deck to PowerPoint. Return whether it was saved and nothing in it needs another look.

        PowerPoint may never answer. GRIM can then be used again while the export goes on.
        """
        from PySide6.QtWidgets import QMessageBox
        if not (self._preview_is_deck or self.preview_deck()):
            return False
        if not self.output_edit.text().strip():
            self._browse_output()
        if not self.export_report():
            return False
        worker = self._worker
        waiting = QMessageBox(parent or self)
        waiting.setWindowTitle('Exporting PPT Deck')
        waiting.setText('The PPT deck is being exported. GRIM closes after that.')
        waiting.addButton('Keep GRIM open', QMessageBox.ButtonRole.RejectRole)
        # The tab has cleared the job when this arrives: it was connected first.
        self._thread.finished.connect(waiting.accept)
        waiting.exec()
        stay = waiting.clickedButton() is not None
        waiting.deleteLater()
        # A warning about the report, such as a title past its box, can only be acted on with the deck.
        return not stay and not self.has_unexported_deck() and not worker.notes

    def add_plots_to_deck(self):
        """Keep the reviewed plots, building them first when needed."""
        if self.job_is_running():
            self._show_error(f'Wait for the current {self.busy_operation()} to finish.')
            return False
        if self._preview_is_deck or not self._preview_is_current:
            if not self.build_preview():
                return False
        kind = self.plot_type_combo.currentText()
        return self._add_section(
            f'{kind}, {self.polarization_combo.currentText()}', self._preview_plan,
            warnings=self._active_selection_notices() + self._last_plan_warnings,
            sources=tuple((entry.dataset_id, entry.name, weakref.ref(entry.grid))
                          for entry in self._selected_entries()))

    def add_figure_to_deck(self, canvas_key):
        """Add a figure drawn in the Plotting tab as a full-size slide."""
        if self.job_is_running():
            self._show_error(f'Wait for the current {self.busy_operation()} to finish.')
            return False
        try:
            label, plot = self._figure_source.capture(canvas_key)
            title = self.deck_title_edit.text().strip() or 'RCS Report'
            plan = plan_figure_slide(plot, slide_title=f'{title} — {label}')
        except Exception as exc:
            self._show_error(f'The figure could not be added. {exc}')
            return False
        caption = plot.title if len(plot.title) <= 60 else plot.title[:59].rstrip() + '…'
        return self._add_section(f'Figure: {caption}', plan, drawn=True,
                                 sources=self._figure_source.datasets(canvas_key))

    def _add_section(self, label, plan, *, warnings=(), sources=(), drawn=False):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QListWidgetItem
        key, self._next_deck_key = self._next_deck_key, self._next_deck_key + 1
        self._deck[key] = DeckSection(
            key, label, prefix_plot_ids(plan, f's{key:02d}_'), tuple(warnings), tuple(sources), drawn)
        item = QListWidgetItem(label)
        item.setData(Qt.ItemDataRole.UserRole, key)
        self.deck_list.addItem(item)
        self._refresh_deck_rows()
        return self.preview_deck(key)

    def remove_selected_sections(self):
        for item in self.deck_list.selectedItems():
            del self._deck[self._item_key(item)]
            self.deck_list.takeItem(self.deck_list.row(item))
        self._deck_changed()

    def _fill_figure_menu(self):
        self._figure_menu.clear()
        choices = self._figure_source.choices() if self._figure_source is not None else ()
        for key, label in choices:
            self._figure_menu.addAction(label, lambda canvas_key=key: self.add_figure_to_deck(canvas_key))
        if not choices:
            self._figure_menu.addAction('Draw a plot in the Plotting tab first').setEnabled(False)

    # -- preview -----------------------------------------------------------
    def preview_deck(self, section_key=None):
        """Show all sections, optionally opening at one of them."""
        sections = self.deck_sections()
        if not sections:
            self._show_error('Add plots or a figure to the deck first.')
            return False
        if self.job_is_running():
            self._show_error(f'Wait for the current {self.busy_operation()} to finish.')
            return False
        index = 0
        for section in sections:
            if section.key == section_key:
                break
            index += len(section.plan.slides)
        else:
            index = 0
        try:
            self._show_plan(combine_plans(*(section.plan for section in sections)), index, deck=True)
        except Exception as exc:
            self._preview_failed(exc)
            return False
        self._show_preview_message()
        return True

    def _deck_changed(self):
        """Follow a reorder, removal, or dataset change in an open deck preview."""
        self._refresh_deck_rows()
        if not self._preview_is_deck:
            self._update_deck_controls()
        elif self._deck:
            index = self._current_slide_index
            plan = combine_plans(*(section.plan for section in self.deck_sections()))
            if plan.slides != self._preview_plan.slides:
                self._show_plan(plan, index, deck=True)
            self._show_preview_message()
        else:
            self._discard_preview('The deck is empty', 'Add plots or a figure, or build a preview.')

    def _deck_warnings(self):
        sections = self.deck_sections()
        return tuple(
            f'{section.label}: its datasets were changed, renamed, or removed after it was '
            + ('drawn. Draw it again in the Plotting tab, then remove' if section.drawn else 'added. Remove')
            + ' it and add it again to use the current data.'
            for section in sections if section.is_outdated(self._catalog)
        ) + tuple(f'{section.label}: {warning}' for section in sections for warning in section.warnings)

    def _refresh_deck_rows(self):
        for row, section in enumerate(self.deck_sections(), start=1):
            count = len(section.plan.slides)
            suffix = (f' (data changed since {"drawn" if section.drawn else "added"})'
                      if section.is_outdated(self._catalog) else '')
            item = self.deck_list.item(row - 1)
            item.setText(f'{row}. {section.label}, {count} slide{"s" if count > 1 else ""}{suffix}')
            item.setToolTip(item.text() + '\nDouble-click to show this section.')

    def _update_deck_controls(self):
        slides = sum(len(section.plan.slides) for section in self._deck.values())
        idle = not self.job_is_running()
        self.deck_summary_label.setText(
            f'{len(self._deck)} section(s), {slides} slide(s). Sections keep the data, title, and scale '
            'they were added with. Recipes do not store the deck.'
            if self._deck else 'The deck is empty. Export writes the previewed plots.')
        self.add_figure_button.setEnabled(idle and self._figure_source is not None)
        self.remove_section_button.setEnabled(idle and bool(self.deck_list.selectedItems()))
        self.add_to_deck_button.setEnabled(idle)
        self.preview_deck_button.setEnabled(idle and bool(self._deck))
        # Say which of the two an export would write.
        self.export_button.setText(
            'Export PowerPoint' if not self._deck else
            'Export deck to PowerPoint' if self._preview_is_deck else
            'Export current plots only')
