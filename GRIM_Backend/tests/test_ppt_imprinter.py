"""Check that the Image Imprinter changes every picture it was asked to, or none, with stand-ins for PowerPoint's shapes."""
from itertools import product
import os
from types import SimpleNamespace
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from GRIM_Backend.reports.image_imprinter import ApplyOptions, PowerPointBridge, capture_profile_from_shape

FIELDS = ("Left", "Top", "Width", "Height", "CropLeft", "CropTop", "CropRight", "CropBottom")


class Picture:
    """A picture whose edges follow its crop. ``refuses`` holds what PowerPoint refuses to write or read."""

    Type = 13

    def __init__(self, name, *place, refuses=()):
        self.__dict__.update(zip(FIELDS, map(float, place)), Name=name, LockAspectRatio=-1, refuses=refuses, writes=[],
                             PictureFormat=self, Parent=SimpleNamespace(SlideIndex=2, Parent=None))

    def __setattr__(self, field, value):
        self.writes.append(field)
        if field in self.refuses or (field, value) in self.refuses:
            raise RuntimeError(f"{field} refused.")
        if field in ("Width", "Height") and self.LockAspectRatio:
            other = "Height" if field == "Width" else "Width"
            self.__dict__[other] *= value / getattr(self, field)
        if field.startswith("Crop"):
            edge, size = ("Left", "Width") if field in ("CropLeft", "CropRight") else ("Top", "Height")
            cut = value - getattr(self, field)
            self.__dict__[size] -= cut
            if field == "Crop" + edge:
                self.__dict__[edge] += cut
        self.__dict__[field] = value

    def __getattribute__(self, field):
        if field in FIELDS and "read " + field in self.__dict__["refuses"]:
            raise RuntimeError(f"{field} can't be read.")
        return super().__getattribute__(field)

    def place(self):
        return [self.__dict__[field] for field in FIELDS] + [self.LockAspectRatio]


SOURCE = (10, 20, 300, 200, 5, 6, 7, 8)
CHOICES = [ApplyOptions(*chosen) for chosen in product((True, False), repeat=3) if any(chosen)]


class ImprinterTests(unittest.TestCase):
    def setUp(self):
        self.bridge = PowerPointBridge()
        self.profiles = [capture_profile_from_shape(Picture("Source", *SOURCE))]

    def imprint(self, options, *pictures):
        self.bridge.selected_picture_shapes = lambda: (list(pictures), 0)
        return self.bridge.apply_to_selected(self.profiles, options)

    def targets(self, *refuses):
        """Three pictures. The second one has these refusals."""
        return [Picture("A", 60, 70, 100, 50, 1, 2, 3, 4), Picture("B", 80, 90, 120, 60, 0, 0, 0, 0, refuses=refuses),
                Picture("C", 100, 110, 140, 70, 4, 3, 2, 1)]

    def test_every_choice_is_applied(self):
        for options in CHOICES:
            with self.subTest(options=options):
                pictures = self.targets()
                before = [picture.place() for picture in pictures]
                self.assertEqual(self.imprint(options, *pictures), (3, 0))
                for picture, old in zip(pictures, before):
                    new = picture.place()
                    if options.location:
                        self.assertEqual(new[:2], [10, 20])
                    if options.size:
                        self.assertEqual(new[2:4], [300, 200])
                    self.assertEqual(new[4:8], [5, 6, 7, 8] if options.crop else old[4:8])
                    self.assertEqual(new[8], -1)

    def test_a_refused_change_leaves_every_picture_as_it_was(self):
        """Also if PowerPoint refuses to write that value at all: it is the old one still."""
        needs = {"Left": "location", "Top": "location", "Width": "size", "Height": "size"}
        for options, field, always in product(CHOICES, FIELDS, (False, True)):
            if not getattr(options, needs.get(field, "crop")):
                continue
            with self.subTest(options=options, field=field, always=always):
                value = SOURCE[FIELDS.index(field)]
                pictures = self.targets(field if always else (field, value))
                before = [picture.place() for picture in pictures]
                with self.assertRaises(RuntimeError) as caught:
                    self.imprint(options, *pictures)
                moved_by_crop = always and options.crop and needs.get(field)
                if not moved_by_crop:
                    self.assertEqual([picture.place() for picture in pictures], before)
                    self.assertEqual(str(caught.exception), "PowerPoint rejected a formatting change: "
                                     f"{field} refused. All pictures are as they were.")
                else:           # Its new crop has moved this edge, and nothing can move it back.
                    self.assertEqual([picture.place() for picture in (pictures[0], pictures[2])], [before[0], before[2]])
                self.assertEqual(pictures[2].writes, [], "the batch ended before this one")

    def test_what_was_not_asked_for_does_not_matter(self):
        """The width of the first picture can't be written, but only the location was changed."""
        first, second = Picture("A", 60, 70, 100, 50, 1, 2, 3, 4, refuses=("Width",)), self.targets(("Left", 10))[1]
        before = [first.place(), second.place()]
        with self.assertRaisesRegex(RuntimeError, "All pictures are as they were"):
            self.imprint(ApplyOptions(location=True, size=False, crop=False), first, second)
        self.assertEqual([first.place(), second.place()], before)
        self.assertNotIn("Width", first.writes)

    def test_a_picture_that_cannot_be_put_back_is_named(self):
        """The first one takes the new top edge but not the old one. Everything else is put back."""
        first, second = Picture("A", 60, 70, 100, 50, 1, 2, 3, 4, refuses=(("Top", 70.0),)), self.targets("Height")[1]
        before = [first.place(), second.place()]
        with self.assertRaisesRegex(RuntimeError, r"Height refused\. These pictures could not be put back as they were: "
                                    r"'A' on slide 2\. Check them in PowerPoint\.$"):
            self.imprint(ApplyOptions(location=True, size=True, crop=False), Picture("Z", *SOURCE), first, second)
        before[0][1] = 20.0
        self.assertEqual([first.place(), second.place()], before)

    def test_nothing_is_changed_if_a_crop_cannot_be_read(self):
        for whose in ("selected", "captured"):
            with self.subTest(whose=whose):
                pictures = self.targets("read CropLeft") if whose == "selected" else self.targets()
                if whose == "captured":
                    self.profiles = [capture_profile_from_shape(Picture("Source", *SOURCE, refuses=("read CropTop",)))]
                name = "B" if whose == "selected" else "Source"
                with self.assertRaisesRegex(RuntimeError, f"crop of the {whose} picture '{name}' on slide 2, "
                                            "so no picture was changed.*uncheck Imprint Crop"):
                    self.imprint(ApplyOptions(), *pictures)
                self.assertEqual([picture.writes for picture in pictures], [[], [], []])
                self.assertEqual(self.imprint(ApplyOptions(crop=False), *pictures), (3, 0))
                self.assertEqual([picture.Left for picture in pictures], [10, 10, 10])


if __name__ == "__main__":
    unittest.main()
