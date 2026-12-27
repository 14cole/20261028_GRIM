"""Small workflow actions layered onto the existing validated assembly form."""
from __future__ import annotations
import os
from pathlib import Path


def suggest_response_mapping(dataset_ids, folder, existing=None, *, cancel_check=lambda: False, progress_callback=None):
    """Exact filename-stem suggestions only; physical compatibility is not inferred."""
    existing = existing or {}
    by_stem = {}
    wanted = {value.casefold() for value in dataset_ids if not existing.get(value)}
    scanned = 0
    for root, _dirs, files in os.walk(folder, followlinks=False):
        if cancel_check():
            raise InterruptedError("Library search canceled.")
        for filename in files:
            if cancel_check():
                raise InterruptedError("Library search canceled.")
            path = Path(root) / filename
            scanned += 1
            if progress_callback is not None and scanned % 128 == 0:
                progress_callback(scanned)
            if path.suffix.casefold() == '.grim' and path.stem.casefold() in wanted and path.is_file():
                by_stem.setdefault(path.stem.casefold(), []).append(str(path.resolve()))
    unique, ambiguous, missing = {}, {}, []
    for dataset_id in dataset_ids:
        if str(existing.get(dataset_id, '')).strip():
            continue
        matches = sorted(by_stem.get(dataset_id.casefold(), []))
        if len(matches) == 1:
            unique[dataset_id] = matches[0]
        elif matches:
            ambiguous[dataset_id] = matches
        else:
            missing.append(dataset_id)
    return unique, ambiguous, missing


class MappingWorkflowMixin:
    def _suggest_library_folder(self):
        from PySide6.QtWidgets import QFileDialog, QProgressDialog
        from .library_scan import LibraryScan
        if getattr(self, '_library_scan', None) is not None:
            self._library_scan.cancel.set()
            return
        folder = QFileDialog.getExistingDirectory(self, 'Suggest response files from a library folder')
        if not folder: return
        worker = LibraryScan(self._required_ids, folder, self.mapping())
        self._library_scan = worker
        self._library_progress = QProgressDialog('Searching response files…', 'Cancel', 0, 0, self)
        self._library_progress.setWindowTitle('Library search')
        self._library_progress.canceled.connect(worker.cancel.set)
        self.destroyed.connect(worker.cancel.set)
        worker.signals.done.connect(self._library_scan_done)
        worker.signals.progress.connect(self._library_scan_progress)
        self._library_progress.show()
        worker.start()

    def _library_scan_progress(self, count):
        if getattr(self, '_library_progress', None) is not None:
            self._library_progress.setLabelText(f'Searched {count:,} files…')

    def _library_scan_done(self, payload):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem, QDialogButtonBox
        from GRIM_Backend.ui.no_wheel import NoWheelComboBox
        worker, result, error = payload
        if worker is not getattr(self, '_library_scan', None):
            return
        self._library_scan = None
        canceled = worker.cancel.is_set()  # Closing the progress window sets it too.
        self._library_progress.close()
        self._library_progress.deleteLater()
        self._library_progress = None
        if canceled:
            return
        if error:
            self.catalog_notice.emit(error)
            return
        if tuple(self._required_ids) != worker.identifiers or self.mapping() != worker.mapping:
            self.catalog_notice.emit('Response mappings changed during search; search the current selection again.')
            return
        unique, ambiguous, missing = result
        dialog = QDialog(self)
        dialog.setWindowTitle('Review response mappings')
        dialog.resize(750,400)
        layout = QVBoxLayout(dialog)
        label = QLabel('These files are named like the features. Check that each one is right. Responses that are already set are kept.')
        label.setWordWrap(True)
        layout.addWidget(label)
        keys = list(unique) + list(ambiguous)
        table = QTableWidget(len(keys),2)
        table.setHorizontalHeaderLabels(['Dataset ID', 'Response file'])
        choices = {}
        for i,key in enumerate(keys):
            table.setItem(i,0,QTableWidgetItem(key))
            combo = NoWheelComboBox()
            combo.addItem('Leave unmapped', '')
            for path in [unique[key]] if key in unique else ambiguous[key]:
                combo.addItem(path,path)
            if key in unique: combo.setCurrentIndex(1)
            choices[key] = combo
            table.setCellWidget(i,1,combo)
        table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(table)
        notice = QLabel(f'{len(unique)} unique match(es); {len(ambiguous)} ambiguous ID(s). Choose ambiguous files explicitly.\nNo filename match: ' + (', '.join(missing) or 'none'))
        notice.setWordWrap(True)
        layout.addWidget(notice)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.Accepted:
            for key,combo in choices.items():
                if combo.currentData(): self.set_path(key,combo.currentData())


class AssemblyWorkflowMixin:
    def create_variant_path(self, path, name):
        from GRIM_Backend.assembly.panel import (
            write_feature_assembly_recipe, _features_only_grim_output_path, _recipe_target_path,
        )
        if self.job_is_running():
            raise ValueError('Wait for the current assembly operation before creating a variant.')
        name = str(name).strip()
        if not name: raise ValueError('Enter a variant name.')
        target = _recipe_target_path(path)
        if target.exists():
            raise ValueError('Choose a new recipe filename to preserve existing variants.')
        self._pull_values()
        values = self.recipe_values_with_vehicle_placements(target)
        stem = target.name.removesuffix('.assembly.json').removesuffix('.json')
        output = target.with_name(stem + '_vehicle.grim')
        suffix = 2
        while output.exists() or _features_only_grim_output_path(output).exists():
            output = target.with_name(f'{stem}_{suffix}_vehicle.grim')
            suffix += 1
        if values.output_grim and output.resolve() == Path(values.output_grim).resolve():
            output = target.with_name(f'{stem}_variant_vehicle.grim')
            if output.exists(): raise ValueError('Choose another variant filename; its output already exists.')
        values.output_grim = str(output)
        saved = write_feature_assembly_recipe(values, target, name=self.recipe_name_edit.text(), variant=name)
        self.recipe_variant_edit.setText(name)
        self.output_picker.set_path(str(output))
        self._recipe_path = saved
        self._output_path_changed()
        self._recipe_dirty = False
        self._recipe_source_warnings = ()
        self._update_recipe_status()
        self.status_changed.emit(f'Created variant {name}: {saved.name}. Output: {output.name}. Adjust enabled features and validate before building.')
        return saved

    def _create_variant(self):
        from PySide6.QtWidgets import QInputDialog, QFileDialog
        if self.job_is_running(): return
        name,ok = QInputDialog.getText(self,'Create Assembly variant','Variant name (copies current settings and enabled features)')
        if not ok or not name.strip(): return
        safe = ''.join(c if c.isalnum() or c in '-_' else '_' for c in name.strip())
        default = Path(self._recipe_default_path()).with_name(safe+'.assembly.json')
        path,_ = QFileDialog.getSaveFileName(self,'Save new variant',str(default),'Assembly recipe (*.assembly.json)')
        if path:
            try: self.create_variant_path(path,name)
            except Exception as exc: self._show_error(str(exc))

    def _go_to_requirement(self, item, *_):
        """Open the settings that a checklist row or the message is about."""

        label = item if isinstance(item, str) else item.text(0)
        problems = self._part_problems
        body, review = ('body', ''), ('review', '')
        feature = next((key for key in problems if key[0] in ('point', 'line') and key[1]),
                       next((key for key in problems if key[0] in ('point', 'line')), None))
        wing = next((key for key in problems if key[0] == 'wing'), None)
        if label.startswith('Wing: '):
            wing = ('wing', label.removeprefix('Wing: '))
        routes = {
            'GHOST feature backend': (body, self.base_picker),
            'Body-only baseline when no features enabled': (body, self.base_picker),
            'Clean-body response': (body, self.base_picker), 'Surface mesh': (body, self.surface_picker),
            'Nose azimuth valid': (body, self.nose_azimuth),
            'Surface mesh units': (body, self.surface_units),
            'Reviewed solve ↔ mesh binding': (body, self.check_surface_binding_button),
            'Placement coordinate units': (None, self.coordinate_units),
            'Output response selected': (None, self.output_picker),
            'Frequencies and angles': (review, self.study_fields['study_frequencies_ghz']),
            'Validation warnings reviewed': (review, self.validation_warning_ack),
            'Things to check': (review, self.validation_warning_label),
            'Advanced settings valid': (review, self.shadow_bias),
            'Study scope': (review, self.study_fields['study_frequencies_ghz']),
            'Placements validated': (review, self.preview_button),
            'Body mesh certificate': (review, self.preview_button),
        }
        ring = next((key for key in problems if key[0] == 'ring'), None)
        if label.startswith('Gap: '):
            ring = ('ring', label.removeprefix('Gap: '))
        piece = next((key for key in problems if key[0] == 'piece'), None)
        if label.startswith('Part: '):
            piece = ('piece', label.removeprefix('Part: '))
        placed = next(((kind, label.removeprefix(kind.capitalize() + ': ')) for kind in ('point', 'line')
                       if label.startswith(kind.capitalize() + ': ')), None)
        if placed is not None:
            controls = self.vehicle_feature_controls[placed[0]]
            page, widget = placed, controls['fix']
            self.show_part(*page)
            if not widget.isEnabledTo(self) or widget.isHidden():
                widget = controls['csv'] or controls['edit']
        elif label in ('Placement CSV selected', 'Placement CSV read', 'Every dataset_id mapped',
                     'Mapped response files available') and feature is not None:
            page, widget = feature, (
                self.vehicle_feature_controls[feature[0]]['response'] if feature[1] else
                self.point_csv_picker if feature[0] == 'point' else self.remove_part_button)
        elif (label == 'Wings complete' or label.startswith('Wing: ')) and wing is not None:
            page, widget = wing, None
        elif (label == 'Gaps around the body complete' or label.startswith('Gap: ')) and ring is not None:
            record = self._ring_record(ring[1])
            page, widget = ring, self.ring_page.pickers[
                'without_gap' if record is not None and record['with_gap'] else 'with_gap']
        elif (label == '3-D parts complete' or label.startswith('Part: ')) and piece is not None:
            page, widget = piece, self.piece_page.picker
        else:
            page, widget = routes.get(label, (review, self.readiness_checklist))
        if page is not None:
            self.show_part(*page)
        if widget is None:
            self._focus_wing_gap()
        else:
            self._scroll_to(widget)
            if widget is self.coordinate_units:
                widget.showPopup()

    def _scroll_to(self, widget):
        """Open the sections around a control, bring it into view and focus it."""

        from PySide6.QtWidgets import QWidget
        # A path picker's text field takes the focus; an item view's edit is a method.
        editor = getattr(widget, 'edit', None)
        if isinstance(editor, QWidget):
            widget = editor
        self._reveal(widget)
        widget.setFocus()

    def _focus_wing_gap(self):
        self.wing_page.focus_first_gap()
        self._reveal(self.wing_page.table)

    def _reveal(self, widget):
        """Open the sections around a control and scroll every area around it there."""

        from PySide6.QtCore import QCoreApplication, QEvent
        from PySide6.QtWidgets import QAbstractButton, QAbstractItemView, QScrollArea
        areas, parent = [], widget.parentWidget()
        while parent:
            header = getattr(parent, 'header', None)
            if isinstance(header, QAbstractButton) and hasattr(parent, 'body'):
                header.setChecked(True)
            if isinstance(parent, QScrollArea):
                areas.append(parent)
            parent = parent.parentWidget()
        # What was just opened gets its place now, not after this call.
        QCoreApplication.sendPostedEvents(None, QEvent.LayoutRequest.value)
        # Of a table, the current cell counts. Qt's ensureWidgetVisible does the same, but is
        # content with a field as soon as its text cursor is in view.
        place = widget.rect()
        if isinstance(widget, QAbstractItemView) and widget.currentIndex().isValid():
            place = widget.visualRect(widget.currentIndex()).translated(widget.viewport().pos())
        for area in areas:
            middle, port = widget.mapTo(area.widget(), place.center()), area.viewport()
            area.ensureVisible(middle.x(), middle.y(), min(place.width() + 4, port.width()) // 2,
                               min(place.height() + 100, port.height()) // 2)

    def _fix_next_requirement(self):
        if self._next_requirement:
            self._go_to_requirement(self._next_requirement)
