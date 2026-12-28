"""Small workflow actions layered onto the existing validated assembly form."""
from __future__ import annotations
from pathlib import Path


class AssemblyWorkflowMixin:
    def create_variant_path(self, path, name):
        from GRIM_Backend.assembly.model import _features_only_grim_output_path
        from GRIM_Backend.assembly.recipe import _recipe_target_path, write_feature_assembly_recipe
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
        routes = {
            'GHOST feature backend': (body, self.base_picker),
            'Body-only baseline when no features enabled': (body, self.base_picker),
            'Clean-body response': (body, self.base_picker), 'Surface mesh': (body, self.surface_picker),
            'Body turn valid': (body, self.body_turn),
            'Surface mesh units': (body, self.surface_units),
            'Reviewed solve ↔ mesh binding': (body, self.check_surface_binding_button),
            'Placement coordinate units': (None, self.coordinate_units),
            'Output response selected': (None, self.output_picker),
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
                widget = controls['csv']
        elif label in ('Placement CSV selected', 'Placement CSV read', 'Every dataset_id mapped',
                     'Mapped response files available') and feature is not None:
            page, widget = feature, (
                self.vehicle_feature_controls[feature[0]]['response'] if feature[1] else self.remove_part_button)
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
