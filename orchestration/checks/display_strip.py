"""Older review scripts use the Display strip of the Assembly tab. Since UPD-168 Display is a menu: `old_names(space)` gives the workspace
small stand-ins with the names of the strip, which act through the menu. In a version that still has the strip it does nothing.

What the menu no longer has (opacity, detail, size of the arrows, perspective) is accepted and has no effect.
"""


class _List:
    """A combo box over the actions of a submenu."""

    def __init__(self, actions):
        self._actions, self._at = list(actions), 0

    def count(self):
        return len(self._actions)

    def itemText(self, index):
        return self._actions[index].text()

    def itemData(self, index):
        return self._actions[index].data()

    def findText(self, text):
        return next((index for index, action in enumerate(self._actions) if action.text() == text), -1)

    def findData(self, data):
        return next((index for index, action in enumerate(self._actions) if action.data() == data), -1)

    def currentIndex(self):
        checked = [index for index, action in enumerate(self._actions) if action.isCheckable() and action.isChecked()]
        return checked[0] if checked else self._at

    def currentText(self):
        return self.itemText(self.currentIndex())

    def currentData(self):
        return self.itemData(self.currentIndex())

    def setCurrentIndex(self, index):
        if 0 <= index < len(self._actions):
            self._at = index
            self._actions[index].trigger()

    def setCurrentText(self, text):
        self.setCurrentIndex(self.findText(text))


class _Nothing:
    """A control that is gone: it takes a value and does nothing with it."""

    def __init__(self, value=None):
        self._value = value

    def setValue(self, value):
        self._value = value

    def value(self):
        return self._value

    def setChecked(self, value):
        self._value = value

    def isChecked(self):
        return bool(self._value)

    def isActive(self):
        return False

    def setCurrentIndex(self, _index):
        pass

    def count(self):
        return 1

    def itemText(self, _index):
        return ''


def submenu(space, title):
    """The submenu of Display with this title."""
    return next(action.menu() for action in space.btn_display_options.menu().actions() if action.text() == title)


def old_names(space):
    if hasattr(space, 'cmb_camera_preset'):
        return
    space.cmb_camera_preset = _List(submenu(space, 'Camera').actions())
    space.cmb_display_units = _List(space.unit_choices.actions())
    space.cmb_body_render = _List(space.body_choices.actions())
    space.chk_orientation_frames = space.act_arrows
    space.sld_body_opacity, space.sld_orientation_scale = _Nothing(100), _Nothing(100)
    space.cmb_triangle_detail, space.chk_interaction_lod, space.chk_orthographic, space._opacity_timer = _Nothing(), _Nothing(True), _Nothing(True), _Nothing()
