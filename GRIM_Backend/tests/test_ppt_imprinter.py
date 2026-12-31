"""Check that the Image Imprinter changes every picture it was asked to, or none, with stand-ins for PowerPoint's shapes."""
from itertools import product
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from GRIM_Backend.reports import image_imprinter
from GRIM_Backend.reports.image_imprinter import ApplyOptions, PowerPointBridge, capture_profile_from_shape

LOCK = "LockAspectRatio"
FIELDS = ("Left", "Top", "Width", "Height", "CropLeft", "CropTop", "CropRight", "CropBottom")


class Picture:
    """A picture whose edges follow its crop.

    ``refuses`` holds what PowerPoint refuses to write or read, ``once`` what it refuses the first time only,
    and ``ignores`` what it doesn't write the first time, without an error.
    """

    Type = 13

    def __init__(self, name, *place, refuses=()):
        self.__dict__.update(zip(FIELDS, map(float, place)), Name=name, LockAspectRatio=-1, refuses=refuses, once=[],
                             ignores=[], writes=[], PictureFormat=self, Parent=SimpleNamespace(SlideIndex=2, Parent=None))

    def __setattr__(self, field, value):
        self.writes.append(field)
        if (field, value) in self.ignores:
            return self.ignores.remove((field, value))
        if (field, value) in self.once:
            self.once.remove((field, value))
            raise RuntimeError(f"{field} refused.")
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
        if field in (*FIELDS, LOCK, "Type", "GroupItems", "PictureFormat", "PlaceholderFormat"):
            if "read " + field in self.refuses:
                raise RuntimeError(f"{field} can't be read.")
            if "read " + field in self.once:
                self.once.remove("read " + field)
                raise RuntimeError(f"{field} can't be read now.")
        return super().__getattribute__(field)

    def place(self):
        return [self.__dict__[field] for field in FIELDS] + [self.LockAspectRatio]


def selection(*shapes):
    return SimpleNamespace(Count=len(shapes), Item=lambda number: shapes[number - 1])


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

    def test_a_refused_change_of_the_lock_is_not_called_imprinted(self):
        """A locked aspect ratio gives the picture another width, and one left off changes the next resize."""
        for options, value, silent in product((ApplyOptions(), ApplyOptions(crop=False)), (0, -1), (False, True)):
            with self.subTest(options=options, value=value, silent=silent):
                pictures = self.targets()
                before = [picture.place() for picture in pictures]
                (pictures[1].ignores if silent else pictures[1].once).append((LOCK, value))
                with self.assertRaises(RuntimeError) as caught:
                    self.imprint(options, *pictures)
                reason = "'B' did not take its new size" if silent else f"{LOCK} refused"
                self.assertEqual(str(caught.exception), f"PowerPoint rejected a formatting change: {reason}. "
                                                        "All pictures are as they were.")
                self.assertEqual([picture.place() for picture in pictures], before)

    def test_a_lock_that_stays_off_is_named(self):
        """PowerPoint takes it away from the first picture and never gives it back."""
        pictures = self.targets()
        pictures[0].__dict__["refuses"] = ((LOCK, -1),)
        before = [picture.place() for picture in pictures]
        with self.assertRaisesRegex(RuntimeError, r"could not be put back as they were: 'A' on slide 2\. Check them"):
            self.imprint(ApplyOptions(), *pictures)
        self.assertEqual([picture.place() for picture in pictures], [before[0][:-1] + [0], *before[1:]])

    def test_pictures_are_put_back_if_a_look_at_them_fails(self):
        """PowerPoint is busy after the change, so it is not known at first whether anything has changed."""
        apply = image_imprinter.apply_profile_to_shape

        def busy(profile, shape, options):
            apply(profile, shape, options)
            shape.once.append("read CropLeft")
            raise RuntimeError("PowerPoint is busy.")

        pictures = self.targets()
        before = [picture.place() for picture in pictures]
        with patch.object(image_imprinter, "apply_profile_to_shape", busy), \
                self.assertRaisesRegex(RuntimeError, r"PowerPoint is busy\. All pictures are as they were\."):
            self.imprint(ApplyOptions(), *pictures)
        self.assertEqual([picture.place() for picture in pictures], before)

    def test_a_lock_that_could_not_be_read_at_first_is_kept_too(self):
        for options, silent in product((ApplyOptions(), ApplyOptions(crop=False)), (None, False, True)):
            with self.subTest(options=options, silent=silent):
                pictures = self.targets()
                before = [picture.place() for picture in pictures]
                pictures[1].once.append("read " + LOCK)
                if silent is None:
                    self.assertEqual(self.imprint(options, *pictures), (3, 0))
                    self.assertEqual(pictures[1].place()[-1], -1)
                    continue
                if silent:
                    pictures[1].ignores.append((LOCK, -1))
                else:
                    pictures[1].once.append(("Width", 300))
                with self.assertRaisesRegex(RuntimeError, "All pictures are as they were"):
                    self.imprint(options, *pictures)
                self.assertEqual([picture.place() for picture in pictures], before)
        pictures = self.targets("read " + LOCK)         # Never.
        with self.assertRaisesRegex(RuntimeError, "All pictures are as they were"):
            self.imprint(ApplyOptions(crop=False), *pictures)
        self.assertEqual([picture.__dict__["Left"] for picture in pictures], [60, 80, 100])
        self.assertEqual(self.imprint(ApplyOptions(size=False, crop=False), *pictures), (3, 0))

    def test_a_placeholder_that_cannot_be_read_does_not_shift_the_others(self):
        """What it holds shows in two ways. One is enough."""
        def placeholder(name, *place, holds=13):
            made = Picture(name, *place)
            made.__dict__.update(Type=14, PlaceholderFormat=SimpleNamespace(ContainedType=holds))
            return made

        ways = ("read PlaceholderFormat", "read PictureFormat")
        for unread in ((), ways[:1], ways[1:], ways):
            with self.subTest(unread=unread):
                text = placeholder("Title", *SOURCE, holds=1)
                first, second = placeholder("A", 60, 70, 100, 50, 1, 2, 3, 4), self.targets()[1]
                self.bridge.get_selected_shapes = lambda: selection(text, first, second)
                self.profiles = [capture_profile_from_shape(Picture(name, left, *SOURCE[1:]))
                                 for name, left in (("P", 10), ("Q", 70))]
                before = [first.place(), second.place()]
                first.once.extend(unread)
                options = ApplyOptions(crop=False)
                if unread == ways:
                    with self.assertRaisesRegex(RuntimeError, "did not say whether 'A' is or holds a picture, so nothing"):
                        self.bridge.apply_to_selected(self.profiles, options)
                    self.assertEqual([first.place(), second.place()], before)
                self.assertEqual(self.bridge.apply_to_selected(self.profiles, options), (2, 1))
                self.assertEqual([first.Left, second.Left], [10, 70])

    def test_an_open_lock_stays_open(self):
        picture = self.targets()[0]
        picture.__dict__[LOCK] = 0
        self.assertEqual(self.imprint(ApplyOptions(), picture), (1, 0))
        self.assertEqual(picture.place(), [*SOURCE, 0])
        self.assertNotIn(LOCK, picture.writes)

    def test_a_picture_whose_type_cannot_be_read_does_not_shift_the_others(self):
        """The two captured pictures belong to the two selected ones, in their order."""
        note = SimpleNamespace(Type=17, Name="Note")
        for grouped, refused in product((False, True), ("Type", "GroupItems")):
            if refused == "GroupItems" and not grouped:
                continue
            with self.subTest(grouped=grouped, refused=refused):
                first, second = self.targets()[:2]
                group = Picture("Group", *SOURCE)
                group.__dict__.update(Type=6, GroupItems=selection(note, first))
                self.bridge.get_selected_shapes = lambda: selection(*((group,) if grouped else (note, first)), second)
                self.profiles = [capture_profile_from_shape(Picture(name, left, *SOURCE[1:]))
                                 for name, left in (("P", 10), ("Q", 70))]
                before = [first.place(), second.place()]
                asked = group if refused == "GroupItems" else first
                for action in (self.bridge.capture_selected,
                               lambda: self.bridge.apply_to_selected(self.profiles, ApplyOptions())):
                    asked.once.append("read " + refused)
                    with self.assertRaises(RuntimeError) as caught:
                        action()
                    self.assertEqual(str(caught.exception), f"PowerPoint did not say whether {asked.Name!r} is or holds "
                                     "a picture, so nothing was done. Try again, or select the pictures without it.")
                    self.assertEqual([first.place(), second.place()], before)
                self.assertEqual(self.bridge.apply_to_selected(self.profiles, ApplyOptions()), (2, 1))
                self.assertEqual([first.Left, second.Left], [10, 70])


if __name__ == "__main__":
    unittest.main()
