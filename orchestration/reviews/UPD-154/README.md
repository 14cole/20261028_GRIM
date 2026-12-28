# UPD-154: the way back from Checks and options, mesh normals to see, shadowing by default, examples

- **Version:** `9068b682`, corrected in `4d3add91`, from the Assembly session. The owner asked for it.

**State: right, and merged into `main` as `0adfe0b9`.**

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
| 300 random meshes: the side that the view shows and the side that the calculation uses | The same |
| Saved vehicles | Keep their choice of shadowing |

## Corrected on the way

1. Two closed solids that share a face, one of them drawn inside out: the view showed that one red, while the calculation turns it right by itself. Now both say the same.
2. A saved vehicle that has only a body showed "Nothing to show yet" in the 3-D view after it was opened, also in older versions. Now the body is there at once.
3. `Vehicle` says it in plain words when a mesh is given in place of the response, and `flip_normals` also counts for a mesh that is found beside the response.
4. The tooltip and the guide say that both sides of a fin without thickness count.

## Tests

New tests for the button, the normals, the default and both examples, and for each point above. The complete runs on Linux and Windows are on the page of [UPD-156](../UPD-156/README.md).
