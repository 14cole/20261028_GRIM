"""Datasets that are renamed into copies survive, and bistatic runs report their segments.

    python -m unittest tests.test_kept_files      # from the GHOST folder
"""
import tempfile
import unittest
from pathlib import Path

from ghost_backend.data_tools.cem_tools.errors import CemToolError
from ghost_backend.data_tools.cem_tools.operations import rename_files
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_bistatic_rcs_2d

TWO_BOXES = """Title: boxes
Segment: one 2
properties: 2 -10 0 0 0
0 0 0 .05
0 .05 .05 .05
.05 .05 .05 0
.05 0 0 0
Segment: two 2
properties: 2 -10 0 0 0
.2 0 .2 .05
.2 .05 .25 .05
.25 .05 .25 0
.25 0 .2 0
IBCS_Resistances:
Dielectrics:
"""


class KeptFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def files(self, folder=None):
        return {path.name: path.read_text() for path in (folder or self.folder).iterdir() if path.is_file()}

    def test_renamed_copies_never_replace_a_source_unasked(self):
        for name in ("a.grim", "aa.grim"):
            (self.folder / name).write_text(name)
        before = self.files()
        with self.assertRaisesRegex(CemToolError, "output exists"):
            rename_files(self.folder, self.folder, "a", "aa")
        self.assertEqual(self.files(), before)
        rename_files(self.folder, self.folder, "a", "aa", overwrite=True)
        self.assertEqual(self.files(), {"a.grim": "a.grim", "aa.grim": "a.grim", "aaaa.grim": "aa.grim"})

    def test_renamed_into_another_folder_and_in_place(self):
        for name in ("a.grim", "aa.grim", "b.grim"):
            (self.folder / name).write_text(name)
        rename_files(self.folder, self.folder / "out", "a", "aa")
        self.assertEqual(self.files(self.folder / "out"), {"aa.grim": "a.grim", "aaaa.grim": "aa.grim"})
        rename_files(self.folder, None, "a", "aa", in_place=True)
        self.assertEqual(self.files(), {"aa.grim": "a.grim", "aaaa.grim": "aa.grim", "b.grim": "b.grim"})

    def test_bistatic_runs_report_their_segments(self):
        geometry = build_geometry_snapshot(*parse_geometry(TWO_BOXES))
        result = solve_bistatic_rcs_2d(geometry, [1.], [0.], [0., 90.], geometry_units="meters")
        self.assertEqual(result["metadata"]["segment_count"], 2)


if __name__ == "__main__":
    unittest.main()
