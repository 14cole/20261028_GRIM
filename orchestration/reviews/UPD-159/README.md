# UPD-159: code that only kept older files is gone from Assembly and the PO Solver

- **Version:** `6e336922`, from the Assembly session. The owner asked for it: no code that only keeps older files or older ways of working. The other tabs keep theirs for now.

**State: right, and merged into `main` as `02019cb3`.**

## What is new

- **A saved vehicle opens only if it has the present format**, which GRIM has written since [UPD-129](../UPD-129/README.md). An older one is refused: "NAME was saved by another version of GRIM (recipe version 12, and this one reads 13). Put the vehicle together again." The version checked on the owner's PC (`27f42d0b`) wrote format 12.
- Gone with it: the conversions of the formats 5 to 12, the older lists of response files (manifests), the old phase preset, and the record of GHOST's removed Line Expansion page. About 1,150 lines fewer, and no result changes.
- Files that don't say in which conventions they were solved, such as SENTRi's, are read as before.

## Checked

The code and its tests read in full.

| | Result |
| --- | --- |
| Nine vehicles saved with `main` before this update ([saved_before.py](../UPD-153/saved_before.py)) | open, and give the same field |
| Files of 10 other formats, without a format, with missing entries, or with a mirror from before the axes: opened, dropped on the tab, resumed as a draft, and built from the command line ([older_files.py](older_files.py)) | refused each time with the reason. The open vehicle stays as it was, and nothing is written |
| Body files from the PO Solver, from GHOST's round-body page and from SENTRi tables, turned and moved ones, against exact fields ([body_axes.py](../UPD-129/body_axes.py), [round_body.py](../UPD-129/round_body.py), [edges.py](../UPD-125/edges.py)) | as on `main` |
| Dropped files, repeated lines, fins with two sides, mirrored parts, parts that lie on their side, the examples ([UPD-148](../UPD-148/README.md), [153](../UPD-153/README.md), [154](../UPD-154/README.md), [155](../UPD-155/README.md), [144](../UPD-144/README.md)) | right |

## Tests

Seven tests of older formats are gone, as intended, and the check from the command line has a vehicle of the present format now. The complete runs on Linux and Windows are on the page of [UPD-156](../UPD-156/README.md).
