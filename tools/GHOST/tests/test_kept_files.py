"""Files that must survive: datasets that are renamed into copies, and the frequencies a sweep has saved.

    python -m unittest tests.test_kept_files      # from the GHOST folder
"""
import copy
import errno
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ghost_backend.data_tools.cem_tools.errors import CemToolError
from ghost_backend.data_tools.cem_tools.operations import rename_files
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.checkpoints import FrequencyCheckpoints
from ghost_backend.twod.solver import solve_bistatic_rcs_2d, solve_monostatic_rcs_2d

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

    def test_a_target_that_is_open_elsewhere_costs_no_file(self):
        names, real = ("a.grim", "aa.grim", "aaaa.grim", "b.grim"), os.replace
        for in_place in (False, True):
            for locked in ("aa.grim", "aaaa.grim", "aaaaaaaa.grim"):
                with self.subTest(in_place=in_place, locked=locked):
                    folder = self.folder / f"{in_place} {locked}"
                    folder.mkdir()
                    for name in names:
                        (folder / name).write_text(name)

                    def replace(source, target):
                        if Path(target).name == locked:
                            raise PermissionError(errno.EACCES, "used by another process", str(source))
                        real(source, target)
                    with patch.object(os, "replace", replace), self.assertRaises(PermissionError):
                        rename_files(folder, folder, "a", "aa", in_place=in_place, overwrite=True)
                    after = self.files(folder)
                    self.assertEqual(set(names) - set(after.values()), set())
                    self.assertFalse([name for name in after if name.startswith(".")])
                    if locked == "aaaaaaaa.grim":
                        self.assertEqual(after, {name: name for name in names})

    @unittest.skipUnless(os.name == "nt", "only Windows keeps an open file from being replaced")
    def test_a_file_that_is_really_open(self):
        names = ("a.grim", "aa.grim", "aaaa.grim")
        for in_place in (False, True):
            with self.subTest(in_place=in_place):
                for name in names:
                    (self.folder / name).write_text(name)
                with (self.folder / "aaaa.grim").open(), self.assertRaises(PermissionError):
                    rename_files(self.folder, self.folder, "a", "aa", in_place=in_place, overwrite=True)
                after = self.files()
                self.assertEqual({name: after[name] for name in names}, {name: name for name in names})
                self.assertFalse([name for name in after if name.startswith(".")])

    def test_renaming_in_place_stops_at_an_open_file(self):
        names, real = ("a1.grim", "a2.grim", "a3.grim", "b1.grim"), os.replace

        def replace(source, target):
            if Path(source).name == "a3.grim":
                raise PermissionError(errno.EACCES, "used by another process", str(source))
            real(source, target)
        for overwrite in (False, True):
            for name in names:
                (self.folder / name).write_text(name)
            if not overwrite:
                (self.folder / "b1.grim").unlink()
            with patch.object(os, "replace", replace), self.assertRaises(PermissionError):
                rename_files(self.folder, None, "a", "b", in_place=True, overwrite=overwrite)
            self.assertEqual(self.files(), {"b1.grim" if overwrite else "a1.grim": "a1.grim",
                                            "a2.grim": "a2.grim", "a3.grim": "a3.grim"})

    def test_a_saved_frequency_survives_a_full_disk(self):
        geometry = build_geometry_snapshot(*parse_geometry(TWO_BOXES))
        result = solve_monostatic_rcs_2d(geometry, [1.], [0., 90.], geometry_units="meters")
        store = FrequencyCheckpoints(self.folder, "identity", False, create=True)
        store.save(1., result)
        again, real = copy.deepcopy(result), tempfile.mkstemp
        again["metadata"]["retry"] = True
        for full in ("frequency-", "digest-"):
            def create(*args, **kwargs):
                if kwargs.get("prefix") == full:
                    raise OSError(errno.ENOSPC, "No space left on device")
                return real(*args, **kwargs)
            with patch.object(tempfile, "mkstemp", create), self.assertRaises(OSError):
                store.save(1., again)
            self.assertIsNotNone(store.load(1.), full)
            self.assertNotIn("retry", store.load(1.)["metadata"])
        store.save(1., again)
        self.assertTrue(store.load(1.)["metadata"]["retry"])

    def test_bistatic_runs_report_their_segments(self):
        geometry = build_geometry_snapshot(*parse_geometry(TWO_BOXES))
        result = solve_bistatic_rcs_2d(geometry, [1.], [0.], [0., 90.], geometry_units="meters")
        self.assertEqual(result["metadata"]["segment_count"], 2)


if __name__ == "__main__":
    unittest.main()
