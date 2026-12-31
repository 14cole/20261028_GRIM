"""same_files.py OLD NEW [full]: runs of the PO Solver without "Full wave" write the same files in two checkouts.

The example rocket and a box: bare, coated, with a coating for each block, with limited bounces, with GHOST's round
body, with turned normals. Every entry of the two files is compared to the last bit, with the words that they hold.
With "full", runs of bare metal with "Full wave" in both instead.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def make(tree, out, full):
    sys.path[:0] = [tree, tree + "/tools/GHOST", os.path.join(HERE, "../../checks/full_wave")]
    from bodies import box, write_stl
    from GRIM_Backend.po.calculation import mesh_estimate as m
    assert os.path.abspath(m.__file__).startswith(os.path.abspath(tree)), m.__file__
    example = os.path.join(tree, "GRIM_Backend/po/example")
    rocket = os.path.join(example, "rocket.exo")
    ram = os.path.join(out, "ram.csv")
    with open(ram, "w") as file:
        file.write("frequency_hz,resistance_ohm,reactance_ohm\n5e8,100,140\n4e9,140,160\n")
    write_stl(os.path.join(out, "box.stl"), box((-0.2, -0.3, -0.05), (0.2, 0.3, 0.05)))
    looks = dict(azimuths_deg=[0.0, 33.0, 60.0, 90.0, 145.0], elevations_deg=[0.0, 20.0], frequencies_ghz=[1.0, 2.5])
    from GRIM_Backend.geometry.surface import read_surface_blocks
    names = list(read_surface_blocks(rocket)[2])
    runs = {
        "bare": (rocket, "in", {}), "one_bounce": (rocket, "in", dict(bounces=1)), "coated": (rocket, "in", dict(coating=ram)),
        "blocks": (rocket, "in", dict(block_coatings={name: ram if i == 0 else None for i, name in enumerate(names)})),
        "ghost": (rocket, "in", dict(round_body=True)), "ghost_coated": (rocket, "in", dict(round_body=True, coating=ram)),
        "box": (os.path.join(out, "box.stl"), "m", {}), "box_turned": (os.path.join(out, "box.stl"), "m", dict(flip_normals=True)),
        "small": (os.path.join(out, "box.stl"), "mm", dict(bounces=2))}
    if full:
        runs = {name: (mesh, units, dict(more, full_wave=True)) for name, (mesh, units, more) in runs.items() if name in ("bare", "box", "box_turned")}
        looks["frequencies_ghz"] = [0.4, 1.0, 1.5]
    for name, (mesh, units, more) in runs.items():
        said = []
        made = m.estimate_body_from_mesh(mesh, units=units, output_grim=os.path.join(out, name + ".grim"),
                                         progress_callback=lambda done, _all, words: said.append(words), **looks, **more)
        with open(os.path.join(out, name + ".txt"), "w") as file:
            file.write(repr((made["warnings"], sorted({words.split(",")[0].split("(")[0] for words in said if not any(c.isdigit() for c in words)}))))


def main():
    import numpy as np
    old, new = sys.argv[1:3]
    with tempfile.TemporaryDirectory() as folder:
        folders = [os.path.join(folder, "a"), os.path.join(folder, "b")]
        for tree, out in zip((old, new), folders):
            os.mkdir(out)
        going = [subprocess.Popen([sys.executable, "-W", "ignore", __file__, "make", tree, out, *sys.argv[3:]]) for tree, out in zip((old, new), folders)]
        assert all(each.wait() == 0 for each in going)
        wrong = 0
        for name in sorted(each for each in os.listdir(folders[0]) if each.endswith(".grim")):
            with np.load(os.path.join(folders[0], name)) as a, np.load(os.path.join(folders[1], name)) as b:
                other = [key for key in sorted(set(a.files) | set(b.files))
                         if key not in a.files or key not in b.files or a[key].tobytes() != b[key].tobytes()]
                said = [open(os.path.join(each, name[:-5] + ".txt")).read() for each in folders]
                print(f"{name}: {len(a.files)} entries, different: {other or 'none'}; words of the run {'the same' if said[0] == said[1] else said}")
                for key in other:
                    if key in a.files and key in b.files and a[key].dtype.kind in "US" and a[key].size == 1:
                        one, two = str(a[key]), str(b[key])
                        at = next((i for i, (x, y) in enumerate(zip(one, two)) if x != y), min(len(one), len(two)))
                        print(f"   {key}: …{one[max(0, at - 60):at + 60]}…  /  …{two[max(0, at - 60):at + 60]}…")
                wrong += bool(other) or said[0] != said[1]
        print(f"=== {wrong} WRONG" if wrong else "=== all the same")


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make(*sys.argv[2:4], "full" in sys.argv[4:])
    else:
        main()
