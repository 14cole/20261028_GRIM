"""The folders of the parts list in the tab: their rows, their page, and moving parts into them.

They belong to the vehicle, but only sort its parts: a change leaves the drawing, the checks and the
result as they are. Which folders are closed is a matter of the window and is not saved.
"""
from __future__ import annotations

import copy

from .folders import KINDS, inside


def _shared(folders):
    """The innermost folder that all of these are in."""

    first, *others = folders
    return next(first[:depth] for depth in range(len(first), -1, -1)
                if all(inside(each, first[:depth]) for each in others))


class PartFolderMixin:
    _closed_folders = frozenset()       # those whose parts are not listed
    _marked = ()                        # the keys of the selected rows
    _folder_on_page = None
    _folder_of_files = None             # where the parts of dropped files go

    def _build_folder_page(self, layout):
        from PySide6.QtWidgets import QFormLayout, QLineEdit

        form = QFormLayout()
        self.folder_name = QLineEdit(layout.parentWidget())
        self.folder_name.editingFinished.connect(self._folder_name_entered)
        form.addRow("Name:", self.folder_name)
        layout.addLayout(form)
        layout.addStretch(1)

    def _forget_folder_view(self):
        """Another vehicle has other folders, all open."""

        self._closed_folders, self._marked = frozenset(), ()
        self._folder_on_page = self._folder_of_files = None

    # ---- the rows ----------------------------------------------------------

    def _list_rows(self, parts):
        """[(part or folder, how deep in folders, whether it is closed)] as the list shows them."""

        known, folders = {part.key: part for part in parts[1:]}, self.model.values.folders
        rows, closed = [(parts[0], 0, False)], self._closed_folders     # the body comes first
        for folder, key in folders.arranged(list(known)):
            outer = folder if key else folder[:-1]
            if any(outer[:depth] in closed for depth in range(1, len(outer) + 1)):
                continue
            rows.append((known[key], len(folder), False) if key else
                        (self._folder_row(folder, known), len(folder) - 1, folder in closed))
        return rows

    def _folder_row(self, folder, known):
        from .vehicle_ui import VehiclePart

        held = [known[key] for key in self.model.values.folders.within(folder) if key in known]
        used = {part.used for part in held} - {None}
        return VehiclePart(
            "folder", folder, folder[-1], f"{len(held)} part{'' if len(held) == 1 else 's'}" if held else "empty", "",
            used=None if not used else used.pop() if len(used) == 1 else 1,
            problem="\n".join(part.problem for part in held if part.problem and part.used != 0))

    def _parts_of(self, key):
        """The keys of the parts that a row stands for: itself, or all in the folder."""

        return tuple(self.model.values.folders.within(key[1])) if key[0] == "folder" else (key,)

    def _open_to_selected(self):
        """Open the folders that the selected part or folder is in, so that it is listed."""

        kind, name = self._selected_part
        outer = name[:-1] if kind == "folder" else self.model.values.folders.of((kind, name))
        self._closed_folders -= {outer[:depth] for depth in range(1, len(outer) + 1)}

    def _close_folder(self, folder, closed):
        self._closed_folders = self._closed_folders | {folder} if closed else self._closed_folders - {folder}
        if closed and self._selected_part != ("folder", folder) and inside(self._selected_folder(), folder):
            self._selected_part = ("folder", folder)
        self._refresh_vehicle_ui()

    def _folder_row_clicked(self, row):
        folder = self._shown_rows[row][0].name
        self._close_folder(folder, folder not in self._closed_folders)

    # ---- where a new part goes ----------------------------------------------

    def _selected_folder(self):
        """The folder that is selected, or that the selected part is in."""

        kind, name = self._selected_part
        return name if kind == "folder" else self.model.values.folders.of((kind, name))

    def _folder_for_new(self):
        return self._selected_folder() if self._folder_of_files is None else self._folder_of_files

    # ---- changes -----------------------------------------------------------

    def _change_folders(self, change):
        """Let ``change`` work on a copy, as a build that goes on may read the folders of the vehicle."""

        folders = copy.deepcopy(self.model.values.folders)
        change(folders)
        if folders != self.model.values.folders:
            self.model.values.folders = folders
            self._set_recipe_dirty(result_too=False)

    def _folder_is_now(self, before, now):
        """What the window knows about a folder follows it to its new name or place."""

        follow = lambda folder: (*now, *folder[len(before):]) if inside(folder, before) else folder
        self._closed_folders = frozenset(map(follow, self._closed_folders))
        self._marked = tuple((kind, follow(name)) if kind == "folder" else (kind, name) for kind, name in self._marked)
        if self._selected_part[0] == "folder":
            self._selected_part = ("folder", follow(self._selected_part[1]))

    def _movable(self):
        """(the marked folders, the marked parts) without what is in one of these folders."""

        marked, of = self._marked or (self._selected_part,), self.model.values.folders.of
        folders = [name for kind, name in marked if kind == "folder"]
        outermost = [folder for folder in folders
                     if not any(folder != each and inside(folder, each) for each in folders)]
        return outermost, [key for key in marked if key[0] in KINDS and key[1]
                           and not any(inside(of(key), folder) for folder in outermost)]

    def _move_marked(self, folder):
        """Put the marked parts and folders in a folder, or in none for ()."""

        held, parts = self._movable()
        for each in held:
            if inside(folder, each) or each[:-1] == folder:
                continue                    # it can't be in itself, or is there
            to = (*folder, self.model.values.folders.free_name(each[-1], folder))
            self._change_folders(lambda folders: folders.move(each, to))
            self._folder_is_now(each, to)
        of = self.model.values.folders.of
        self._change_folders(lambda folders: folders.put([key for key in parts if of(key) != folder], folder))
        if folder in self._closed_folders:          # it stays closed, so that the next ones can follow
            self._marked, self._selected_part = (), ("folder", folder)
        self._refresh_vehicle_ui()

    def _dropped_in_list(self, row):
        self._move_marked(self._shown_rows[row][0].name if row >= 0 else ())

    def _add_folder(self, holding=False):
        """Make a folder in the selected one, or around the marked parts, and ask for its name on its page."""

        held, parts = self._movable() if holding else ((), ())
        of = self.model.values.folders.of
        outer = _shared([*(folder[:-1] for folder in held), *map(of, parts)]) if held or parts else self._selected_folder()
        folder = (*outer, self.model.values.folders.free_name("New folder", outer))
        self._change_folders(lambda folders: folders.add(folder))
        if held or parts:
            self._move_marked(folder)
        self.show_part("folder", folder)
        self._edit_folder_name()

    def _edit_folder_name(self):
        self.folder_name.setFocus()
        self.folder_name.selectAll()

    def _remove_folder(self, folder):
        """Remove a folder. Its parts stay, in the one that it was in."""

        before = self.model.values.folders.names(folder)
        self._change_folders(lambda folders: folders.remove(folder))
        self._closed_folders -= {folder, *(each for each in self._closed_folders if any(
            inside(each, one) for one in before))}
        self.show_part(*(("folder", folder[:-1]) if folder[:-1] else ("body", "")))

    def _folder_name_entered(self):
        """Take the name once the click that ended the typing is over: the rows may change places then."""

        from PySide6.QtCore import QTimer

        folder, name = self._folder_on_page, self.folder_name.text().strip()
        if folder is not None and name != folder[-1]:
            vehicle = self.model                # another one may be open by then, with a folder of this name
            QTimer.singleShot(0, lambda: self.model is vehicle and self._rename_folder(folder, name))

    def _take_folder_name(self):
        """Take a name that is still being typed."""

        if self._folder_on_page is not None:
            self._rename_folder(self._folder_on_page, self.folder_name.text().strip())

    def _rename_folder(self, folder, name):
        folders = self.model.values.folders
        if folder not in folders.parts or folder[-1] == name:
            return                              # it was taken already, or another vehicle is open by now
        now, taken = (*folder[:-1], name), {each[-1].casefold() for each in folders.names(folder[:-1]) if each != folder}
        if not name or name.casefold() in taken:
            if name:
                self._announce(f"Another folder is already named {name}.")
            now = folder
        self._change_folders(lambda folders: folders.move(folder, now))
        self._folder_is_now(folder, now)
        self._folder_on_page = None
        self._refresh_vehicle_ui()

    def _show_folder_page(self, folder):
        if folder != self._folder_on_page:          # what is being typed stays
            self._folder_on_page = folder
            self.folder_name.setText(folder[-1])

    # ---- the menu of the list ------------------------------------------------

    def _list_menu(self):
        """The menu for the marked rows."""

        from PySide6.QtWidgets import QMenu

        self._take_folder_name()                    # the click ended the typing of a name, which counts first
        menu, folders = QMenu(self.parts_table), self.model.values.folders
        held, parts = self._movable()
        if held or parts:
            to, homes = menu.addMenu("Move to"), {*(folder[:-1] for folder in held), *map(folders.of, parts)}
            for folder in folders.all():
                if homes != {folder} and not any(inside(folder, each) for each in held):
                    to.addAction(" › ".join(folder).replace("&", "&&"),
                                 lambda folder=folder: self._move_marked(folder))
            if homes != {()}:
                to.addAction("No folder", lambda: self._move_marked(()))
            if not to.isEmpty():
                to.addSeparator()
            to.addAction("New folder", lambda: self._add_folder(holding=True))
        else:
            menu.addAction("New folder", self._add_folder)
        if len(held) == 1 and not parts:
            menu.addAction("New folder in it", self._add_folder)
            menu.addAction("Rename", self._edit_folder_name)
            menu.addAction("Remove folder", lambda: self._remove_folder(held[0]))
        return menu

    def _show_list_menu(self, place):
        from PySide6.QtCore import Qt

        menu = self._list_menu()
        menu.setAttribute(Qt.WA_DeleteOnClose)
        menu.popup(self.parts_table.viewport().mapToGlobal(place))
