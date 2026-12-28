"""The folders of the parts list. They sort the parts of a vehicle, and change nothing in its result.

A folder is written as the names from the outermost one to its own, such as ``("Fasteners", "Size one")``,
and ``()`` is the list itself. A part is its key ``(kind, name)``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re

KINDS = ("piece", "ring", "point", "line")      # of the parts that can be in a folder: all but the body


def _in_order(name):
    """Sorts names as a person does: Size 2 before Size 10."""

    return [int(text) if number % 2 else text for number, text in enumerate(re.split(r"(\d+)", name.casefold()))]


def inside(folder, outer):
    """Whether a folder is ``outer`` or somewhere in it."""

    return folder[:len(outer)] == outer


@dataclass
class PartFolders:
    parts: dict[tuple, list[tuple[str, str]]] = field(default_factory=dict)     # {folder: the parts right in it}

    def names(self, outer=()):
        """The folders right in this one, in order."""

        return sorted((folder for folder in self.parts if folder[:-1] == outer), key=lambda each: _in_order(each[-1]))

    def all(self, outer=()):
        """The folders in this one and in those, each after the one that it is in."""

        return [each for folder in self.names(outer) for each in (folder, *self.all(folder))]

    def of(self, part):
        """The folder that a part is in, or ()."""

        return next((folder for folder, parts in self.parts.items() if part in parts), ())

    def within(self, outer):
        """The parts of a folder, with those of the folders in it."""

        return [part for folder, parts in self.parts.items() if inside(folder, outer) for part in parts]

    def free_name(self, name, outer=()):
        """The name itself, or with a number after it if a folder there has it."""

        used, unique, number = {folder[-1].casefold() for folder in self.names(outer)}, name, 2
        while unique.casefold() in used:
            unique, number = f"{name} {number}", number + 1
        return unique

    def add(self, folder):
        """Make sure that a folder is there, and those that it is in; return it as it is written there."""

        found = ()
        for name in folder:
            found = next((each for each in self.names(found) if each[-1].casefold() == name.casefold()), (*found, name))
            self.parts.setdefault(found, [])
        return found

    def put(self, parts, folder=()):
        """Put parts in a folder, or in none."""

        for part in parts:
            for held in self.parts.values():
                if part in held:
                    held.remove(part)
        if folder:
            self.parts[self.add(folder)] += parts

    def rename_part(self, before, now):
        """A part has another name, or is of another kind now."""

        folder = self.of(before)
        self.put([before])
        self.put([now], folder)

    def move(self, folder, to):
        """Give a folder another name or place; it takes what is in it along."""

        self.parts = {to + each[len(folder):] if inside(each, folder) else each: parts
                      for each, parts in self.parts.items()}

    def remove(self, folder):
        """Remove a folder. What is in it goes to the one that it was in."""

        outer, within = folder[:-1], self.names(folder)
        self.put(list(self.parts[folder]), outer)
        held = {each: self.parts.pop(each) for each in self.all(folder)}
        del self.parts[folder]
        for each in within:                     # all of them are out by now: one may have the name of this folder
            now = (*outer, self.free_name(each[-1], outer))
            self.parts.update({now + inner[len(each):]: parts for inner, parts in held.items() if inside(inner, each)})

    def arranged(self, parts, outer=()):
        """[(folder, None) or (its folder, part)] of these parts in the order of the list: folders first."""

        rows = []
        for folder in self.names(outer):
            rows += [(folder, None), *self.arranged(parts, folder)]
        held = set(self.parts.get(outer, ())) if outer else set(parts) - {
            part for each in self.parts.values() for part in each}
        return rows + [(outer, part) for part in parts if part in held]

    # ---- in the file of a vehicle ------------------------------------------

    def saved(self, outer=()):
        """As it is written in the file of a vehicle."""

        return [{"name": folder[-1], "parts": [list(part) for part in self.parts[folder]],
                 "folders": self.saved(folder)} for folder in self.names(outer)]

    @classmethod
    def read(cls, records):
        """The folders that the file of a vehicle holds."""

        found, wrong = cls(), ValueError("The saved vehicle's folders can't be read.")

        def take(records, outer):
            if not isinstance(records, list):
                raise wrong
            for record in records:
                try:
                    name, parts = record["name"], [tuple(part) for part in record["parts"]]
                    within = record["folders"]
                except (TypeError, KeyError, IndexError):
                    raise wrong from None
                folder = (*outer, name)
                known = {each[-1].casefold() for each in found.names(outer)} if isinstance(name, str) else ()
                if not isinstance(name, str) or not name.strip() or name.casefold() in known or any(
                        len(part) != 2 or part[0] not in KINDS or not isinstance(part[1], str) or found.of(part)
                        or parts.count(part) > 1 for part in parts):
                    raise wrong
                found.add(folder)
                found.put(parts, folder)
                take(within, folder)

        take(records, ())
        return found
