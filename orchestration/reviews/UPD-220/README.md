# UPD-220, PPT: six small faults that the owner chose to have fixed

Commit cc89f4aafcd7a5e15d58bc5e1b0a72bd067c868d, one commit on `main`. The owner chose "Do 1-6" in the PPT session. Reviewed on `main` 9afda8b1 (tree a5795b32448e249cd6e4ad7ccef2f8092a0ac834), and together with UPD-221 (tree e7ad517b859e832ab8b6259a4b171d18a21eb7d2).

| What | Check | Result |
| --- | --- | --- |
| **Statistics** warn if uneven azimuth steps give a part of the sweep more weight than its angle. The numbers stay as they are. | [Against my own count](uneven.py) for about 40,000 random sweeps, in degrees and radians, for all looks, for sectors and for bands | right but for 0.2%, see below |
| | [Statistics before and after](same_statistics.py), 1,500 random ones | the same numbers |
| **Add Plotting figure** no longer takes an older picture of the same type when the plot of the last click was refused, canceled, or is still being prepared. | [Every kind of plot](every_figure.py) as drawn, zoomed and recolored, and after another theme; Hold; ISAR image, composite and azimuth against range; refused plots | every drawn plot is taken, every refused one is refused. `main` took the older picture |
| | [During and after changes](figure_after_changes.py): a large plot while it is prepared, once it is drawn, after Cancel, after another click, slider, Auto Plot, Clear | all right; `main` took the older picture twice |
| **Names:** a dataset that is renamed while its plot is being prepared marks the slide. | the same script | marked, and not marked once it is drawn again or has its old name back; `main` did not mark it |
| **A failed export** names its temporary file if that can't be deleted. | the update's own tests, read | right |
| **Titles** that don't fit even in the smallest letters are named in a warning. | the update's own tests, read. In a template the check needs the real PowerPoint | on the list for the owner's PC |
| **The Image Imprinter** puts back every picture of a batch that PowerPoint refuses halfway, and names those that it can't put back. | the update's own tests with a stand-in for PowerPoint, read | on the list for the owner's PC |

My earlier PPT checks give what they gave before: [slides against Plotting](../../cross_review/results/second_round/scripts/ppt_transfer.py), [sweeps across the seam](../../cross_review/results/third_round/scripts/ppt_seam.py) (1,173 random sets, 0 wrong), [counted samples](../../cross_review/results/second_round/scripts/ppt_counted.py) (4,011 sets, 0 wrong), [frequencies of several files](../../cross_review/results/second_round/scripts/ppt_frequencies.py) (18,088 sets, 0 wrong).

**Two trifles, no reason to wait:**
- In a file that holds radians, a single missing look counts as a gap or as a coarse step, depending on rounding. It matters only for sweeps or sectors of fewer than about 50 looks, and only for the warning.
- In a sector or a partial sweep the crowded part can go around through the part that was not measured. The text then says for example "between 170 and 10 deg" for a sweep from 0 to 180 with fine steps at both ends.

**Seen on the way, already in `main`:** opening another tab, such as PPT, while Plotting prepares a large plot drops that plot. After coming back the status bar still says "Preparing waterfall plot…". Changing between Plotting and ISAR says "Pending plot canceled after changing tabs." This goes to the Plotting session.

**Tests:** 119 of 119 files on Linux together with UPD-221. All recorded numbers of the PPT, Plotting and ISAR pages are the same as in `main`. 1,786 random actions on the PPT tab and 553 on the Plotting tab without an error. Windows (run 52543354554): 105 of 105 test files at the first try, 3,641 random actions without an error, 14 of 14 probes (FREDDY's with the new search as the truth, run 52548936745).
