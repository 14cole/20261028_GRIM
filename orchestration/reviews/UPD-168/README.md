# UPD-168: Display is a small menu

- **Version:** `a8841314`, from the Assembly session. The owner approved it, the session says.

**State: right, and merged into `main` as `414c69e9`.**

## What is new

- **Display is a menu now:** the camera, the units, the body as solid, solid with edges or wireframe, and the arrows. Before, it opened a strip that pushed the whole tab down.
- Opacity, facet detail, arrow size and the perspective view are gone. The view draws what their usual values gave.
- The skin distance reads 0.0394 in, not 0.039370078740 in. The value itself is kept exactly.
- The body's page no longer asks for a mesh when one is chosen, and the sentence under the table of results is gone.

No result changes, and no calculation is touched.

## Checked

The code and its tests read in full, and a script in GRIM's window: [display_menu.py](display_menu.py).

| | Result |
| --- | --- |
| Each entry of the menu, with the mouse and with the keyboard, in every theme | does what it says, and its mark is right |
| 52 pictures of the 3-D view, before and after | the same |
| A large mesh while it is turned by hand, as a solid and as a wireframe | follows the mouse, and is whole again afterward |
| The units of the view, before and after one is chosen by hand | right on the axes and in the lists |
| The skin distance with many digits, saved and opened again | kept exactly |
| Random steps | no error |

## Seen on the way

After **New vehicle**, the 3-D view kept the units of the vehicle before. That was so before this update, too, and is corrected with [UPD-170](../UPD-170/README.md).

## Tests

Tested together with UPD-164 to 170, as they are in `main` now. The figures stand on the page of [UPD-164 to 166](../UPD-166/README.md#tests).
