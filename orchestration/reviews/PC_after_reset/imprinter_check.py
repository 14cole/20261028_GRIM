r"""GRIM's Image Imprinter with the real PowerPoint, in a presentation of its own that has no window and is never saved.

    GRIM_FOLDER\.venv\Scripts\python.exe imprinter_check.py GRIM_FOLDER

It imprints crop, size and location on three pictures, and lets one property of one picture refuse its new value, as PowerPoint does
halfway through a batch. Every picture must then stand where it stood. It doesn't touch the owner's presentations, windows or selection,
and it ends PowerPoint only if it wasn't running before. About a minute.
"""
import itertools
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from PySide6.QtGui import QImage

from GRIM_Backend.reports import image_imprinter as imprinter

NAMES = 'CropLeft', 'CropTop', 'CropRight', 'CropBottom', 'Width', 'Height', 'Left', 'Top'
counts = [0, 0]


def told(good, text):
    counts[not good] += 1
    print('right' if good else 'WRONG', text, flush=True)


def owner(shape, name):
    return shape.PictureFormat if name.startswith('Crop') else shape


def values(shape):
    return [float(getattr(owner(shape, name), name)) for name in NAMES]


def put(shape, new):
    shape.LockAspectRatio = 0
    for name in NAMES[:4]:
        setattr(shape.PictureFormat, name, 0.0)
    for name, value in zip(NAMES, new):
        setattr(owner(shape, name), name, value)
    shape.LockAspectRatio = -1


def farthest(found, wanted):
    return max(abs(a - b) for one, other in zip(found, wanted) for a, b in zip(one, other))


class Refusing:
    """The real picture, but one property refuses its first new value."""

    def __init__(self, real, name, done):
        self.__dict__.update(real=real, name=name, done=done)

    def __getattr__(self, name):
        value = getattr(self.real, name)
        return Refusing(value, self.name, self.done) if name == 'PictureFormat' else value

    def __setattr__(self, name, value):
        if name == self.name and not self.done:
            self.done.append(name)
            raise RuntimeError(f'{name} refused')
        setattr(self.real, name, value)


def imprint(source, targets, options):
    """What GRIM does after a click on Capture and one on Imprint, with these pictures as the selection. Returns its message."""
    bridge = imprinter.PowerPointBridge()
    bridge.selected_picture_shapes = lambda: (targets, 0)
    try:
        bridge.apply_to_selected([imprinter.capture_profile_from_shape(source)], options)
    except RuntimeError as problem:
        return str(problem)
    return 'done'


def check(presentation, folder):
    slide, shapes = presentation.Slides.Add(1, 12), []                                      # an empty layout
    for number, (wide, high) in enumerate(((400, 300), (640, 360), (300, 500), (400, 300))):
        picture = QImage(wide, high, QImage.Format.Format_RGB32)
        picture.fill(0xff000000 + 0x3a5f20 * (number + 1))
        assert picture.save(str(folder / f'{number}.png'))
        shapes.append(slide.Shapes.AddPicture(str(folder / f'{number}.png'), 0, -1, 30.0, 30.0, -1, -1))
    source, targets = shapes[0], shapes[1:]
    whole = values(source)[4:6]
    put(source, (20.0, 10.0, 30.0, 5.0, 210.0, 144.0, 60.0, 80.0))
    starts = ((0.0, 0.0, 0.0, 0.0, 320.0, 180.0, 40.0, 50.0), (12.0, 8.0, 40.0, 0.0, 150.0, 260.0, 400.0, 100.0), (0.0, 25.0, 5.0, 60.0, 275.5, 201.25, 333.3, 222.2))
    print(f'     a picture of 400 by 300 pixels is {whole[0]:.1f} by {whole[1]:.1f} points large')
    options = {'crop, size and location': (1, 1, 1), 'size': (0, 1, 0), 'location': (1, 0, 0), 'crop': (0, 0, 1)}
    for label, (location, size, crop) in options.items():
        chosen = imprinter.ApplyOptions(location=bool(location), size=bool(size), crop=bool(crop))
        changed = [name for name, on in zip(NAMES, [crop] * 4 + [size] * 2 + [location] * 2) if on]
        for target, start in zip(targets, starts):
            put(target, start)
        answer, want = imprint(source, targets, chosen), dict(zip(NAMES, values(source)))
        off = max(abs(float(getattr(owner(target, name), name)) - want[name]) for target in targets for name in changed)
        told(answer == 'done' and off <= 0.05, f'{label}: {answer}, off by at most {off:.4f} points')
        worst, messages = 0.0, set()
        for name, refusing in itertools.product(changed, range(3)):
            for target, start in zip(targets, starts):
                put(target, start)
            before, done = [values(target) for target in targets], []
            chain = [Refusing(target, name, done) if number == refusing else target for number, target in enumerate(targets)]
            message, now = imprint(source, chain, chosen), farthest([values(target) for target in targets], before)
            worst = max(worst, now)
            messages.add((bool(done), 'All pictures are as they were.' in message))
            if now > 0.05 or not done or 'All pictures are as they were.' not in message:
                print(f'       {name} of picture {refusing + 1}: off by {now:.3f} points, {message}')
        told(worst <= 0.05 and messages == {(True, True)}, f'{label}, one property refused at each of three pictures: put back within {worst:.4f} points')
    # Large crops that change sides. PowerPoint may refuse a left and a right crop that together take away more than the picture.
    everything, wide = imprinter.ApplyOptions(location=True, size=True, crop=True), whole[0]
    for label, old, new in (('from the left to the right', (.6, .1), (.1, .6)), ('from the right to the left', (.1, .6), (.6, .1))):
        put(source, (new[0] * wide, 0.0, new[1] * wide, 0.0, 200.0, 150.0, 60.0, 80.0))
        put(shapes[3], (old[0] * wide, 0.0, old[1] * wide, 0.0, 180.0, 140.0, 300.0, 200.0))
        before = values(shapes[3])
        answer = imprint(source, [shapes[3]], everything)
        off = farthest([values(shapes[3])], [values(source) if answer == 'done' else before])
        told(answer == 'done' and off <= 0.05, f'a crop of 60 percent moves {label}: {answer} (off by {off:.3f} points)')
        put(shapes[3], before)
        answer = imprint(source, [Refusing(shapes[3], 'Height', [])], everything)
        off = farthest([values(shapes[3])], [before])
        told(off <= 0.05, f'   the same, and the height is refused: {answer} (off by {off:.3f} points)')
    # Pictures in a group that was made smaller. PowerPoint then rounds in the group's own units, and GRIM reads each size back.
    put(source, (20.0, 10.0, 30.0, 5.0, 210.0, 144.0, 60.0, 80.0))
    note = slide.Shapes.AddTextbox(1, 500.0, 300.0, 80.0, 30.0)
    for target, start in zip(targets, starts):
        put(target, start)
    group = slide.Shapes.Range([shape.Name for shape in (*targets, note)]).Group()
    group.LockAspectRatio = -1
    group.Width = 0.37 * float(group.Width)
    bridge = imprinter.PowerPointBridge()
    bridge.get_selected_shapes = lambda: slide.Shapes.Range([group.Name])
    held = bridge.selected_picture_shapes()[0]
    for label, crop in (('size', False), ('crop and size', True)):
        try:
            bridge.apply_to_selected([imprinter.capture_profile_from_shape(source)], imprinter.ApplyOptions(location=False, size=True, crop=crop))
            answer = 'done'
        except RuntimeError as problem:
            answer = str(problem)
        off = max(abs(float(getattr(shape, name)) - float(getattr(source, name))) for shape in held for name in ('Width', 'Height'))
        locked = all(int(shape.LockAspectRatio) for shape in held)
        told(len(held) == 3 and answer == 'done' and off <= 0.05 and locked,
             f'{label} in a group: {answer}, {len(held)} pictures off by at most {off:.4f} points, aspect ratio {"still locked" if locked else "no longer locked"}')


def main():
    pythoncom, client = imprinter.pythoncom, imprinter.win32com.client
    pythoncom.CoInitialize()
    try:
        client.GetActiveObject('PowerPoint.Application')
        running = True
    except Exception:
        running = False
    application = client.Dispatch('PowerPoint.Application')
    print(f'PowerPoint {application.Version} build {application.Build}, {"was running" if running else "started by this script"}')
    others = int(application.Presentations.Count)
    presentation = application.Presentations.Add(0)                                          # without a window
    try:
        with tempfile.TemporaryDirectory(prefix='grim-imprinter-', ignore_cleanup_errors=True) as folder:
            check(presentation, Path(folder))
    finally:
        presentation.Saved = -1
        presentation.Close()
        told(int(application.Presentations.Count) == others, "the owner's presentations are as before")
        if not running and not int(application.Presentations.Count):
            application.Quit()
    print(f'{"ALL IN" if not counts[1] else "NOT ALL RIGHT"}: {counts[0]} right, {counts[1]} wrong')


if __name__ == '__main__':
    main()
