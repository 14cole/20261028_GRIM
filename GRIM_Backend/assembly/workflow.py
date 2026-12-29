"""Small workflow actions layered onto the existing validated assembly form."""
from __future__ import annotations


class AssemblyWorkflowMixin:
    def _go_to_requirement(self, label):
        """Open the settings that the message is about."""

        problems = self._part_problems
        body, review = ('body', ''), ('review', '')
        feature = next((key for key in problems if key[0] in ('point', 'line') and key[1]),
                       next((key for key in problems if key[0] in ('point', 'line')), None))
        routes = {
            'GHOST feature backend': (body, self.base_picker),
            'Clean-body response': (body, self.base_picker), 'Surface mesh': (body, self.surface_picker),
            'Body turn valid': (body, self.body_turn),
            'Surface mesh units': (body, self.surface_units),
            'Placement coordinate units': (None, self.coordinate_units),
            'Output response selected': (None, self.output_picker),
            'Validation warnings reviewed': (review, self.validation_warning_ack),
            'Things to check': (review, self.validation_warning_label),
            'Advanced settings valid': (review, self.shadow_bias),
            'Study scope': (review, self.study_fields['study_frequencies_ghz']),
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
        elif label in ('Every dataset_id mapped', 'Mapped response files available') and feature is not None:
            page, widget = feature, (
                self.vehicle_feature_controls[feature[0]]['response'] if feature[1] else self.remove_part_button)
        elif (label == 'Gaps around the body complete' or label.startswith('Gap: ')) and ring is not None:
            record = self._ring_record(ring[1])
            page, widget = ring, self.ring_page.pickers[
                'without_gap' if record is not None and record['with_gap'] else 'with_gap']
        elif (label == '3-D parts complete' or label.startswith('Part: ')) and piece is not None:
            page, widget = piece, self.piece_page.picker
        else:
            page, widget = routes.get(label, (review, self.validation_qa_label))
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
        # What was just opened gets its place now, not after this call. Each section around
        # another one asks for its place only after the inner one has got its own.
        for _section in range(8):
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
        if self._next_requirement == 'Placement CSV read':
            self.refresh_dataset_ids()
        elif self._next_requirement:
            self._go_to_requirement(self._next_requirement)
