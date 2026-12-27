"""Old names of what UPD-122 moved from tools/GHOST into GRIM_Backend, for check scripts that were written before.

Python loads this file by itself when its folder is on PYTHONPATH. Only scripts outside the checkout get the old
names. Code of GRIM that still asks for one fails here as it does for a user. In a version from before the move the
old files are there, and this file is never asked.
"""
import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import os
import pathlib
import sys


def new_names():
    table = importlib.util.spec_from_file_location('move_table', pathlib.Path(__file__).resolve().parents[2] / 'reviews' / 'structure' / 'move_table.py')
    module = importlib.util.module_from_spec(table)
    table.loader.exec_module(module)
    return {**module.MODULES, **{f'tests.{name}': f'GRIM_Backend.tests.{name}' for name in module.TESTS}}


def who_asks():
    """The file whose code imports, not Python's own import files and not GRIM's function that loads a GHOST module by name."""
    frame = sys._getframe(1)
    while frame:
        file = frame.f_code.co_filename.replace('\\', '/')
        if not file.startswith('<frozen') and '/importlib/' not in file and not file.endswith(('/moved/sitecustomize.py', '/integrations/ghost.py')):
            return file
        frame = frame.f_back
    return ''


class Moved(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    names = new_names()

    def find_spec(self, name, path=None, target=None):
        if name not in self.names:
            return None
        grim = importlib.util.find_spec('GRIM_Backend')
        root = pathlib.Path(next(iter(grim.submodule_search_locations))).resolve().parent if grim else None
        if root is None or not (root / (self.names[name].replace('.', '/') + '.py')).is_file():
            return None
        asks = os.path.realpath(who_asks()).replace('\\', '/').lower()
        if asks.startswith(root.as_posix().lower() + '/'):
            print(f'WRONG  GRIM itself asks for the old name {name}: {asks}', flush=True)
            return None
        return importlib.machinery.ModuleSpec(name, self)

    def create_module(self, spec):
        module = importlib.import_module(self.names[spec.name])
        self.own = getattr(self, 'own', {})
        self.own[spec.name] = module.__spec__
        return module

    def exec_module(self, module):
        for name, own in self.own.items():              # the import system has just written the old name over it
            if sys.modules.get(own.name) is module:
                module.__spec__ = own


sys.meta_path.append(Moved())
