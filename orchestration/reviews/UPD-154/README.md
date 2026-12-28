# UPD-154: the way back from Checks and options, mesh normals to see, shadowing by default, examples

- **Version:** `9068b682`, from the Assembly session. The owner asked for it.

**State: two small corrections asked for. A tried correction is in [proposed.diff](proposed.diff).**

## What is new

- **Checks and options** has a **Back** button that leads to the part that was open before.
- **Show mesh normals** under the body's **More options** colors the skin: blue where it faces the viewer, red where it faces away. In the PO Solver tab, **Show normals** does the same for a mesh with holes.
- A new vehicle starts with shadowing on: the body hides parts behind it. A saved vehicle keeps its choice.
- An example each for the Assembly tab and the PO Solver tab, with files to drop and a script that does the same without a window (`GRIM_Backend/assembly/example`, `GRIM_Backend/po/example`, class `Vehicle`).

## Checked

In the real window ([in_window.py](in_window.py), [po_example.py](po_example.py)) and the 3-D view against the normals that the calculation uses ([normals.py](normals.py)):

| | Result |
| --- | --- |
| Assembly's example as its README says, in the window, by script, and by script with a Python without a window toolkit | The same field |
| The PO Solver's example, in the same three ways | The same field |
| 112 random vehicles by script and in the window with the same settings | The same refusals, and the same fields bit for bit |
| The way back, from every kind of part, with the mouse; also 250 random steps | 0 faults |
| Colors, texts and key of the normals in all four themes | Right and readable |
| 300 random meshes: the side that the view shows and the side that the calculation uses | The same, apart from point 1 |
| Saved vehicles | Keep their choice of shadowing |

## To correct

1. **New: two closed solids that share a face, one of them drawn inside out,** such as a mirrored part in a CAD export. The view shows that solid red, treats both as open and offers **Flip mesh normals**. The calculation turns it right by itself, and a flip only turns the other solid red. `for_the_view` drops copies of faces before it looks for shared faces. *(`normals.py … same=300`, `in_window.py … normals`)*
2. **Older: a saved vehicle that has only a body, or a body and a part that stays where it was solved,** shows "Nothing to show yet" in the 3-D view after it is opened, and **Show mesh normals** shows nothing, until something is changed. `load_recipe_path` draws only for vehicles with a CSV of points or lines. *(`in_window.py … opened`)*

## Small points, as you like

- A fin without thickness that the mesh draws from one side is blue on one side and red on the other. Both sides count there since UPD-153, but the tooltip and the guide say that the body should be blue all around.
- `Vehicle("rocket.stl")`, a mesh in place of the response, gives NumPy's text about pickled data.
- `Vehicle(…, flip_normals=True)` does nothing if the mesh is found beside the response.
- A 2-D file in `add_3d_part` is refused with words of the window: "Use + Add part → Line expansion…".
