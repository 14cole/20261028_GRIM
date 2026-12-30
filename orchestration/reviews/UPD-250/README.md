# UPD-250, PO Solver and Assembly: every block of an Exodus mesh gets a name of its own

Commit b096bff888ffb8f80d6b66fdb896c6b4704b0e86. It corrects P-OPS2 of [Codex's review of the PO Solver](../../cross_review/results/po_codex/README.md).

**Result: right.**

**The fault:** blocks named "fin" (number 16), "fin" (26) and "fin (16)" were read as "fin (16)", "fin (26)" and "fin (16)". A coating for one of them went to both. Now the first one is "fin (16) (16)".

## Checked

- [`block_names.py`](block_names.py): Exodus files of two to five blocks with random names and numbers, many of them alike or like the names that GRIM gives. 7,989 files: every block has a name of its own, a name that occurs once stays as it is, and the order of the blocks changes nothing. In `main` 81 of 8,032 files had a name twice.
- The session's new test passes on Python 3.11 and 3.13, as do the other tests of surface files and of Assembly's features.

The reader is shared with the Assembly tab. Files whose names are all different are read as before.

**Not done, and said so:** P-OPS1, a shell triangle on half of a solid's side takes the whole side away. GRIM warns of the hole.

## Start

    python -W ignore block_names.py CHECKOUT SEED SECONDS
