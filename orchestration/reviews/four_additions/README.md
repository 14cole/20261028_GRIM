# Four small additions the owner approved on 2026-12-29

Each comes as an update of its own. What it has to do, and how it is checked here:

| Addition | What it has to do | Check |
| --- | --- | --- |
| Assembly: a line on Results | Says that the vehicle has changed since the build, and only then. Goes away after a new build or when the change is taken back. Files replaced on disk count too; eyes, folders, names, the view and saving don't | [changed_since.py](changed_since.py): every setting changed and taken back, six files replaced on disk, New, Open, a canceled build, a build that can't run |
| PPT: a question before closing | GRIM asks before it closes with slides that weren't exported since they were added or changed. A failed or canceled export keeps GRIM open | [close_with_deck.py](close_with_deck.py): 27 cases with GRIM's real questions, answered by clicks. A stand-in writes the file, because only Windows has PowerPoint |
| FREDDY: a notice at the results of Inverse Design and Material Mix | Says that the setup or a material file has changed since the search, and only then | [freddy_changed.py](freddy_changed.py): every setting and layer changed and taken back, files replaced on disk, projects, and changes made while GRIM was in the background |
| ISAR: samples weighted by their spacing | Lowers the false return beside a strong target in sweeps with mixed steps. An even sweep keeps its image to the last bit | [weighted_samples.py](../../cross_review/results/fifth_round/scripts/tabs/weighted_samples.py), a trial with its results in [tabs.md](../../cross_review/results/fifth_round/tabs.md) |

On `main` 77ac60b6 the first two scripts report what is missing: the line never appears (17 of its checks), and GRIM closes with an unsaved deck without a word.

All four are in `main` since 2026-12-29: PPT with UPD-222, Assembly with [UPD-225 and the ISAR weighting with UPD-230](../UPD-225_to_230/README.md), FREDDY with [UPD-224](../UPD-224_and_231/README.md).
