"""Puts the remedies tried in the review of UPD-073 into a checkout, and nothing else. They are an offer, not the update.

    tried.py CHECKOUT

1. po/workspace.py, entries(): keep only the materials that belong to the mesh. It kept every coating chosen since GRIM was started, so that a plain
   mesh got "The mesh has other blocks than before" with "Use these settings" and at every new start.
2. po/entries.py, po/workspace.py, po/runs.py: Qt writes C:/folder/file on Windows, the rest of GRIM C:\\folder\\file. Turned where a path comes in: a mesh, a
   coating, an area, a result. Otherwise the same file stands twice in the list of runs and among the last meshes.
3. po/runs.py, about(): keep the text once it is made. Loading the module of the solver walks through the whole backend folder three times, 0.13 s on Windows,
   and the list did so for every finished run at every check mark and change of the theme.
"""
import sys
from pathlib import Path

CHANGES = {
    'GRIM_Backend/po/workspace.py': [
        ('area=self.area, materials={key: file for key, file in self.materials.files.items() if file},', 'area=self.area, materials=dict(self._agreed),'),
        ('        self.area = str(path)\n', '        self.area = str(Path(path)) if path else ""\n')],
    'GRIM_Backend/po/entries.py': [
        ('''        path = str(path).strip().strip('"')\n        if path != self._path:\n''', '''        path = str(path).strip().strip('"')\n        path = str(Path(path)) if path else ""  # Qt writes C:/folder on Windows\n        if path != self._path:\n'''),
        ('            self._folder = str(Path(file).parent)\n', '            file = str(Path(file))\n            self._folder = str(Path(file).parent)\n')],
    'GRIM_Backend/po/runs.py': [
        ('        self.path, self.entries, self.settings = str(path), entries, settings\n', '        self.path, self.entries, self.settings = str(Path(path)), entries, settings\n        self._about = ""\n'),
        ('        self.record, self.axes = result_record(self.path)\n', '        self.record, self.axes = result_record(self.path)\n        self._about = ""\n'),
        ('''        counted = load_ghost_module("ghost_backend.assembly.mesh_estimate").what_is_counted(self.record)\n        return f"{self.record['mesh']}, {counted}"\n''',
         '''        if not self._about:                     # the module is slow to load, and the list asks often\n            counted = load_ghost_module("ghost_backend.assembly.mesh_estimate").what_is_counted(self.record)\n            self._about = f"{self.record['mesh']}, {counted}"\n        return self._about\n''')],
}


def put_into(checkout):
    for name, changes in CHANGES.items():
        path = Path(checkout) / name
        text = path.read_bytes().decode('utf-8')
        ending = '\r\n' if '\r\n' in text else '\n'
        text = text.replace('\r\n', '\n')
        for old, new in changes:
            if text.count(old) != 1:
                raise SystemExit(f'{name} is another version: {old.strip()[:70]!r} is there {text.count(old)} times')
            text = text.replace(old, new)
        path.write_bytes(text.replace('\n', ending).encode('utf-8'))
        print(f'{name}: {len(changes)} places changed')


if __name__ == '__main__':
    put_into(sys.argv[1])
