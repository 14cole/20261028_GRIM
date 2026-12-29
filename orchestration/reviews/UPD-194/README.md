# UPD-194, Plotting: PIO exports, and recorded scripts that notice replaced files

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8177522169), `509cf57e`, on top of UPD-191. It corrects four faults of the [second review round](../../cross_review/results/second_round/chain.md).

**State: approved** with the [second commit](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8178525785), `3f14c112`. It closes the two rare cases below and corrects two tests that failed on Windows.

## What was checked

| | `main` | now |
| --- | --- | --- |
| Dataset declared exp(−jωt), three points at −14.1, −15.7 and −15.4 in, exported as **PIO** and loaded again | the points lie on the other side of the origin | the same places; a message says that the samples were conjugated |
| Two results loaded one after the other under one file name, then the recorded script | uses the second file twice, no word | stops, writes nothing |
| **Clear**, then more steps with a file whose frequency unit was confirmed | the script reads the file with the wrong unit | the unit is kept |
| **Mask Cut** and saving its result | missing in the script, no word | a comment names both |

[script_random.py](script_random.py) does random work in Plotting (load, add, subtract, offset, save, also over loaded files, another program replacing a file, Clear, delete a row), then runs the recorded script by itself, twice. It must give the files that GRIM saved, or stop, or warn.

| | sessions | same files | stops | warns | silently something else |
| --- | --- | --- | --- | --- | --- |
| UPD-194 | 123 | 90 | 25 | 8 | 2, and 1 more in a series that my own script broke off |
| with the [trial](recorder_trial.diff) | 155 | 103 | 35 | 17 | 0, and 1 at a known limit |
| second commit | 105 | 70 | 28 | 7 | 0 |

The three belonged to two rare cases. The second commit stops with a reason in both:

1. GRIM saves two datasets under one name, and no step of the script makes the second one (it was made before **Clear**). The script then writes the first one over it.
2. A file is loaded, saved over itself unchanged, and later saved over once more with other data. The script changes it again at each run.

Known limit: after GRIM saved data over the file they came from, the script writes that file itself, so it can't tell if another program replaces it later.

- Every message of the script and every comment was read. Names with line breaks can't get code into it.
