"""on_windows.py CHECKOUT [FOLDER]: the mesh's number in the PO Solver tab, in the window itself.

The example rocket and a wing without round skin, in every unit, at two window sizes: what the gray text beside the
units says, in how many lines, how wide the side with the entries is, and what the row below says for frequencies below
and above the number. The same number has to come from MeshShape and stand in a run's warning. Pictures go to FOLDER, or
into the log as base64.
"""
import base64
import math
import os
import sys
import tempfile
import time
from pathlib import Path

if sys.platform != "win32":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
tree = Path(sys.argv[1]).resolve()
folder = Path(sys.argv[2]) if len(sys.argv) > 2 else None
sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]


def main():
    import numpy as np
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QFontInfo
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from GRIM_Backend.geometry.surface import read_surface_blocks
    from GRIM_Backend.po.calculation import mesh_estimate
    from GRIM_Backend.po.tab import PoSolverTab
    from GRIM_Backend.tests.test_assembly_surface_files import write_exodus
    assert Path(mesh_estimate.__file__).resolve().is_relative_to(tree)
    wrong = []

    def check(good, text):
        print(("   right  " if good else "   WRONG  ") + text, flush=True)
        if not good:
            wrong.append(text)

    def until(done, limit=180.0):
        begun = time.monotonic()
        while not done() and time.monotonic() - begun < limit:
            app.processEvents()
            time.sleep(0.01)
        return done()

    def pause(seconds):
        end = time.monotonic() + seconds
        until(lambda: time.monotonic() > end)

    def picture(widget, name):
        shot = widget.grab()
        if folder:
            folder.mkdir(parents=True, exist_ok=True)
            shot.save(str(folder / f"{name}.png"))
            return
        place = os.path.join(tempfile.gettempdir(), f"{name}.png")
        shot.save(place)
        print(f"PICTURE {name}.png")
        text = base64.b64encode(Path(place).read_bytes()).decode()
        for at in range(0, len(text), 900):
            print("B64 " + text[at:at + 900])

    tab = PoSolverTab()
    tab.ensure_loaded()
    page = tab.workspace
    rocket = tree / "GRIM_Backend/po/example/rocket.exo"
    work = Path(tempfile.mkdtemp())
    # A wing with flat bevels, 12 in long, drawn from a mesher: no round skin at all.
    outline = np.array([(-6.0, 0.0), (-4.8, 0.3), (4.8, 0.3), (6.0, 0.0), (4.8, -0.3), (-4.8, -0.3)])
    points = np.concatenate([np.c_[outline[:, 0], np.full(6, y), outline[:, 1]] for y in (0.0, 30.0)])
    cells = [(i, (i + 1) % 6, i + 6) for i in range(6)] + [((i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)]
    cells += [(0, i + 1, i) for i in range(1, 5)] + [(6, i + 6, i + 7) for i in range(1, 5)]
    write_exodus(work / "wing.exo", points, [(1, "TRI3", np.array(cells))], ["wing"])
    ready = lambda: (page._survey is not None and not page._reading() and not page._look.isActive()
                     and page._survey.good_to_ghz is not None and not page._survey.running())
    frequencies = page.axes["frequencies_ghz"]
    frequencies.mode.setCurrentIndex(0)
    font = QFontInfo(page.mesh_size.font())
    print(f"font {font.family()} {font.pointSizeF():g} pt, Python {sys.version.split()[0]}")
    units = {"inches": 0.0254, "feet": 0.3048, "meters": 1.0, "millimeters": 0.001}
    for wide, tall in ((1400, 900), (1000, 700)):
        tab.resize(wide, tall)
        tab.show()
        for name, path in (("rocket", rocket), ("wing", work / "wing.exo")):
            frequencies.list.setText("1, 3")
            page.mesh._choose(str(path))
            page._choose_units("inches")
            check(until(ready), f"{name} has been read")
            pause(0.5)
            shape = mesh_estimate.MeshShape(np.asarray(read_surface_blocks(str(path))[0], float))
            number = shape.coarse_above_ghz()
            for unit, scale in units.items():
                page._choose_units(unit)
                until(ready)
                pause(0.4)
                shown = mesh_estimate.two_digits(number / scale)
                end = ", good past 100 GHz" if shown >= 100 else f", good to {shown:g} GHz"
                label = page.mesh_size
                lines = round(label.heightForWidth(label.width()) / label.fontMetrics().lineSpacing())
                check(label.text().endswith(end) and "\n" not in label.text(),
                      f"{wide} x {tall}, {name}, {unit}: | {label.text()} | {lines} line(s) in {label.width()} px, "
                      f"side {page._entries.width()} px wide, shown in full {label.height() >= label.heightForWidth(label.width())}")
                if name == "rocket":
                    picture(page._entries, f"{wide}_{name}_{unit}")
                # The row below: silent at the number that is shown, and speaking right above it.
                if math.isfinite(shown):
                    for factor, wanted in ((1.0, False), (1.0001, True)):
                        frequencies.list.setText(f"{shown * factor:.8g}")
                        page._look.isActive() and until(lambda: not page._look.isActive())
                        pause(0.15)
                        said = f"The mesh is too coarse above {shown:g} GHz."
                        check((said in page.mesh_hint.text()) == wanted,
                              f"      {shown * factor:.8g} GHz: {page.mesh_hint.text() or 'nothing'}")
                    frequencies.list.setText("1, 3")
            page._choose_units("inches")
        frequencies.list.setText("1, 30")
        page.mesh._choose(str(rocket))
        until(ready)
        pause(0.6)
        picture(page, f"{wide}_rocket_30GHz")
    # A run names the same number.
    out = work / "out.grim"
    told = mesh_estimate.estimate_body_from_mesh(
        str(rocket), units="inches", output_grim=out, frequencies_ghz=[30.0], azimuths_deg=[90.0], elevations_deg=[0.0],
        block_coatings={name: None for name in read_surface_blocks(str(rocket))[2]})["warnings"]
    until(ready)
    in_meters = np.asarray(read_surface_blocks(str(rocket))[0], float) * units["inches"]
    number = f"good to {mesh_estimate.two_digits(mesh_estimate.MeshShape(in_meters).coarse_above_ghz()):g} GHz"
    print(f"the example rocket is {number}")
    check(any(number in text for text in told) and number in page.mesh_size.text(),
          f"the run says: {' '.join(told)[:170]}")
    print(f"=== {len(wrong)} WRONG" if wrong else "=== all right", flush=True)
    sys.stdout.flush()
    os._exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
