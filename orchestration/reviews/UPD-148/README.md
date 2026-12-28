# UPD-148 and UPD-151: files dropped again update their part, and no line is added twice

- **Versions:** `5813c4b3` (UPD-148) and `f9a27bfb` (UPD-151), from the Assembly session. The owner approved both, the session says.

**State: right in all checks. They go into `main` together with UPD-153 to 156, as they are on one branch.**

## What is new

- **UPD-148:** drop the files of a part again, such as `joint.csv` and `joint.grim` after a new solve, and the part takes the new ones. Before, a second part with the same name was added. All parts that use one of the files are updated. For a gap with two files, GRIM reads in the difference file which two it was made from.
- **UPD-151:** a line that is on the vehicle already is not added a second time, also if its CSV has another name, other units or the points the other way round. GRIM says which part it is. The two sides of a fin without thickness count as two places.

## Checked

In the window, with files dropped the way a person drops them ([drop_again.py](drop_again.py)), and with random vehicles ([same_line.py](../UPD-151/same_line.py)):

| | Result |
| --- | --- |
| Each kind of part dropped again: alone, as a pair, the whole vehicle, after saving and opening, with files that are gone or damaged | 60 of 60 right |
| Random drops in any order, 40 on Linux and 40 on Windows | the parts, their files and their points are right after each one |
| The field of a vehicle that was updated | the same as that of a vehicle put together anew |
| 1,500 random vehicles, 1,303 of them with a line that is there already | none told wrong, none missed |
| Both sides of a fin, and mirror images that lie on another part | told apart |

## Tests

Two new tests, for parts dropped again and for the two sides of a sheet. The complete runs are on the page of [UPD-156](../UPD-156/README.md).
