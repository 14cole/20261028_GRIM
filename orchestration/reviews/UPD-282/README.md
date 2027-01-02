# UPD-282: the main guide names what the window has, and files with opposite phase signs are refused

Plotting session, `721cef9b` and `e30a0a34` on `claude/great-wozniak-0th2pz`, starting at `main` 7ddeb487 (with UPD-280).

**State: in `main` since 2027-01-02** (`67fe59ba`).

## What it does

1. **The main guide** names **SENTRi El→GRIM** where it is, under **Dataset Operations**, in both places. It explains the support-referenced difference as a call for scripts, no longer as a button **Support Ref -** that the window doesn't have. Its list of tabs holds **PO Solver**. I had found these by looking up every bold name and every path of the guide in the running window ([`guide_names.py`](../../checks/guide_names.py), [`guide_paths.py`](../../checks/guide_paths.py)).
2. **Files that declare opposite signs of the two-way range phase** are refused by **Coherent +**, **Coherent -**, **Coherent ÷** and the coherent mean of **Join / Merge…**. The samples of one are the complex conjugates of the other's, so a sum or a difference is wrong. `main` combined them without a word. I found this while I checked the first commit, and asked for it as a second one.
3. A dialog that nothing has opened since December 1 is gone.

Importers of GRIM don't write such a declaration, so the owner's files are hardly affected. It can come from a CSV column or from another program's `.grim` file.

## Checked

- **Every pair of 15 declarations** in both orders with the five operations, 1,125 combinations ([`signs.py`](signs.py)): opposite signs are refused, everything else goes on as before, also a file without a declaration, one that contradicts itself, a number, bytes, and a file that names only its time convention beside one that names only its range law. In `main` 80 of them come out wrong.
- **GRIM's own example files** declare no sign, so nothing of GHOST, the PO Solver and Assembly is refused by mistake.
- **In the running window** ([`window.py`](window.py)): **Coherent -** takes the second selected file off the first in both orders, and refuses two files with opposite signs, with both declarations in the message.
- **The guide's example** for scripts runs as printed and gives the same numbers as `coherent_subtract` ([`guide_example.py`](guide_example.py)). Its new sentence is right: different calibration IDs or measurement geometries stop the script call and not **Coherent -**.
- **Names and paths:** the two places of **SENTRi El→GRIM** are found in the window now, and no button **Support Ref -** is left in the guide.
- **Its two changed test files**, 24 and 9 tests, pass on Python 3.11 and 3.13.
- **Complete tests** on `main` plus this update: 129 of 129 files on Linux. On Windows all 115 test files, the 14 window checks and 4,151 random actions, no error ([run](https://github.com/14cole/20261028_GRIM/actions/runs/53217257670)).
- **Random use** of the running window on Linux: 4,692 actions, no error.

Left as it is: a comment in `GRIM_Backend/datasets/calibration.py` still names the button **Support Ref -**. Nobody sees it in the window.
