# UPD-112 to UPD-120: Plotting corrections, and the Assembly session's branch

- **UPD-112, Plotting:** `b5ab1cb0`
- **UPD-120, Assembly and PO Solver:** `dd5e48db`, the whole branch. It contains UPD-113 to 119.

**State: right, all of them.** I read all changed code, guides and tests, compared the new calculations with truths of my own, and tested everything together.

## New calculations

| Part | Compared with | Largest difference |
|---|---|---|
| "Solve the round body with GHOST" in the PO Solver | My own exact series of a sphere off the origin, bare metal and an impedance, for a tilted axis ([round_body_exact.py](round_body_exact.py)) | 0.26 dB for the outline alone. The whole step from STL to file: 0.11 dB bare, 0.06 dB coated |
| Gaps around a round body, from two GHOST files | The difference of the two solutions, placed by hand ([new_parts.py](new_parts.py)) | 2e-16 |
| An inlet or other 3-D part, from one file that is already subtracted | SENTRi tables subtracted in GRIM, in all four ways to number the azimuth | 2e-14 |
| A line from a CSV of points and one 2-D file | The same line typed with exact normals | 2.3e-4 |
| Points that float off the skin | | Reported with their distance, and moved onto the skin when asked |

- A vehicle that the present `main` saved opens in the new version and builds the identical field, also after it was saved anew ([older_vehicle.py](older_vehicle.py)).
- Drawing the 3-D view takes 57 ms instead of 48 ms ([draw_time.py](draw_time.py)). Nobody will notice.
- I looked at all new windows with a rocket as the body ([pictures.py](pictures.py)).

## What is gone, as the owner asked

- **UPD-119:** lines typed by hand and the line CSV with 15 columns. A line is now always a CSV of points and one 2-D file.
- **UPD-120:** the wing part in Assembly, and GHOST's hidden Line Expansion page with all code that only they used. A vehicle that was saved with a wing opens without it and names the wing that is missing. A build without the window refuses such a vehicle.

## The test that got stuck on Windows

It was the test, not GRIM. The test dropped a file on a list that was never shown. On Windows the drop missed the list's row, so GRIM opened its window for a new line and waited for an answer that nobody gave. The corrected test is part of UPD-120.

## All together

| Check | Result |
|---|---|
| Linux | 93 of 93 files, 1,020 tests, 72 of them new. 2,309 recorded results are the same as on `main`, 3 are equal to rounding, none has changed. Only tests and results of the removed parts are gone |
| Windows | 79 of 79 test files, 14 of 14 probes. GHOST's folder alone: 432 tests right |
| Random use on Windows | 6,329 actions without an error |
| My scripts for real windows, on Windows | Right. The four mouse checks that never work on the test machine are the known ones |

## Two small ideas, not faults

- A line around a body has straight pieces between its points. A belt around a tube from only 5 points is off by up to 5.3 percent of the peak, which is what 32 straight pieces give. With the direction of the skin at the ends of each piece it would be 1.2 percent. More points in the CSV do the same.
- When two bodies and a 2-D file are dropped together, GRIM asks which one is the body. `main` also says that the 2-D file needs a line. The new version no longer mentions that file.
