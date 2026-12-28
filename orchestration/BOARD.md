The one route into `main` for updates to the GRIM suite: Plotting, ISAR, PO Solver, Assembly, PPT, Python, FREDDY and GHOST. Sessions enroll and submit by commenting on this issue. The orchestrator reviews every update, cross-reviews it against the others, merges it, and is the only one who edits this page.

**main** is [`7de6c1b8`](https://github.com/14cole/20261028_GRIM/commit/7de6c1b8c36ba455768385cfad16936e772ae861). All tests pass on it, on Windows and Linux. The checks on the owner's Windows PC, with PowerPoint, were made on 2026-12-28 with `b00f9b82`, five updates before ([report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8156130047)). They were right, apart from signs that Excel showed wrong in FREDDY's reports, and four small flaws. This version corrects the reports and all four flaws.

**After you update, run `Setup_GRIM.bat` once more.** It takes less than a minute. It adds `h5py`, which GRIM needs to read newer Exodus meshes, and exchanges PySide6, the library for the windows, for a version without a fault that could end GRIM. The lines with "ERROR" about `pyside6-pdf` and `pyside6-webengine` do no harm, because GRIM uses neither. It must end with "Setup complete".

What you will notice:

- **Plotting: ISAR and Composite show every target with its right level by default.** Before, targets away from the center were too low: the nose of a test rocket, 1.1 m away in a 30° sweep, by 7 dB. The new default method is **Recommended**. An image takes longer, 0.7 s instead of 0.2 s for 401 by 401 samples ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-179/README.md)).
- **Plotting: Mask Cut takes ordinary sweeps and noisy data, and works on Composite too.** Before, it refused everything above about 11,000 samples. 401 by 401 samples take about 5 to 10 s, a full circle of 1,440 by 401 samples 50 to 90 s. If part of a mask lies farther out than the azimuth or frequency steps support, the panel says so, and at which azimuths the cut is right. Draw a mask again if you saved it from an image with only one of **Flip X** and **Flip Y** checked ([Composite](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-182/README.md), [sweeps](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-180/README.md)).
- **PO Solver: choose materials faster, and zoom in the plot.** Drop a material file on a block, on its line or in the view, or give all blocks one material in the line **All blocks**. In the plot, the wheel zooms, a drag moves, and a double click shows all of it again ([materials](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-183/README.md), [zoom](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-184/README.md)).
- **FREDDY: Excel shows its reports right**, with signs such as ± and ε. The picture of the layers can be read with sheets in it, and lines that are too long lose their middle instead of their end ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-181/README.md)).
- **FREDDY: plainer pages.** On Impedance and Off Angle, **Compute** only plots, and **Export IBC CSV…** and **Export angle CSV…** write the files. Rarely needed settings are under **Advanced**, and explanations in **About & Guide**. Only some Bruggeman mixes of lossless plasmas give other results, which were wrong before ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-178/README.md)).
- **GHOST: the Geometry page's plot tools fit in a narrower window.** **Subplots** and **Customize** are gone there, as the owner decided, so **Save** isn't hidden behind an arrow any more. The Solver page keeps both ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-177/README.md)).
- **Assembly: building again under the same output name works at the first click**, and a file that is missing, damaged or of another kind is always named in plain words. GRIM also notices when the response of a part was solved again ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-176/README.md)).
- **GHOST: Cancel ends a run within a second**, also when several processes solve it. Before, it took about two seconds, and could wait forever when one of these processes had ended by itself ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-174/README.md)).
- **GHOST: the fast method (FMM) also solves long thin sheets.** Before, GHOST took a slower one there. A sheet of 2 m at 200 GHz now takes 36 seconds on 4 cores. The results are the same ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-173/README.md)).
- **Assembly: Results over all frequencies and elevations.** Choose **All** in the lists **GHz** and **Elevation**. **Save table…** writes the table as a CSV ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-171/README.md)).
- **Assembly: a cleaner 3-D view.** Many points get smaller dots, only problems have a label, and the title names the vehicle's file ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-172/README.md)).
- **Assembly: GRIM notices when a missing file is back**, as soon as you come back to its window ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-175/README.md)).
- **GHOST: clearer Geometry and Solver pages.** The result plot has one color for each frequency, solid lines for VV and dashed ones for HH. **Show in Plotting** plots a result in the Plotting tab. The entries of the Solver page are there again at the next start. Both pages have one geometry: drop a `.geo` file on either of them ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-166/README.md)).
- **Assembly: "Bare metal: correct slanted looks" is a check box** on the page of a line expansion, in place of the window **Response model**. The two phases and the fade stand under **Advanced** on the same page ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-169/README.md)).
- **Assembly: Display is a small menu** for the camera, the units, a solid or wireframe body, and the arrows ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-168/README.md)). The strict checks, the library records and the mesh registration are gone, and no result changes ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-167/README.md)).
- **Assembly: GRIM says when another program is using a file**, and reads the file as soon as it is free and you come back to the window. Before, it called such a file damaged ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-170/README.md)).
- **Assembly: less to read.** **Checks and options** shows what needs a look, and only when there is something. What you rarely need stands under **Advanced**, which is closed at first. When you export a mesh or a body response again under its name, GRIM reads it again as soon as you come back to its window ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-160/README.md)).
- **PO Solver: a click on a run plots it alone**, and the checkboxes add others. So **Use as the body in Assembly** takes the run that you see. The list of runs stands beside the shape and names the block with its material, the frequencies and the elevations of each run ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-161/README.md)).
- **Assembly: vehicles saved with 27f42d0b or an older version no longer open, and GRIM says so.** Put them together again from the same files. As the owner asked, code that only kept older files or older ways of working is gone from Assembly and the PO Solver ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-159/README.md)).
- **The PO Solver is several times faster, with the same results.** A run of more than a few seconds is shared out among the cores of the PC. On 4 cores, the example rocket at 10 GHz with 360 azimuths and 11 elevations takes 40 seconds in place of six minutes. GHOST's solver for round bodies takes about half the time ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-156/README.md)).
- **Assembly: drop the files of a part again, and the part is updated.** Before, a second part was added. A line that is on the vehicle already isn't added again, also if its CSV has another name or other units ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-148/README.md)).
- **Assembly: a new vehicle starts with shadowing on**, so the body hides the parts behind it. You can switch it off on the body's page, and a saved vehicle keeps its choice. **Checks and options** has a **Back** button now, and **Show mesh normals** under the body's **More options** colors the skin by the side it faces ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-154/README.md)).
- **Assembly: a fin that the mesh draws as a sheet has two sides.** A seam or a part can stand on either of them, and **Mirror** puts it on the other one. The columns `nx, ny, nz` of the CSV say which side is meant ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-153/README.md)).
- **Assembly: GRIM says when GHOST solved a part lying on its side**, as the round-body page does, and offers **Stand it up**. GRIM never checks that box by itself ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-155/README.md)).
- **An example each for Assembly and the PO Solver**, with files to drop and a script that does the same without a window: `GRIM_Backend/assembly/example` and `GRIM_Backend/po/example`.
- **GRIM starts also when a small file of pywin32 is damaged**, the library that talks to PowerPoint. Until now it didn't start at all then, until the file was deleted by hand ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-157/README.md)).
- **Plotting: I/Q views draw almost equal runs at once.** With a file and a copy of it that was calculated again, GRIM stood still for up to minutes ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-158/README.md)).
- **Assembly: the Combine datasets window is gone.** To add complete responses, use **Coherent +** and **Incoherent +** in the Plotting tab. GRIM can no longer open `.asy` files ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-143/README.md)).
- **Assembly: mirror a part across x, y or z.** Three buttons beside **Mirror** choose the axis ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-144/README.md)). The whole tab now says x, y and z in place of nose, tail, left and right, because the sides depend on how the body lies in its mesh. The list behind **Choose which…** shows whole, plain names ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-146/README.md)).
- **Plotting: with Hold, the slider leaves the held curves alone.** It took a held curve away when it came to its place, and it changed its color at each step. In Phase Analysis and Polarization, large cuts left one more curve at each step. Now the held curves stay, and the slider moves one curve in a color of its own ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-149/README.md)).
- **Plotting: each picture of an exported sweep shows its own step.** In Phase Analysis and Polarization, with cuts of more than 25,000 samples, each picture showed the step before. If you still use such pictures, export them again ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-145/README.md)).
- **Assembly: an eye hides a part in the 3-D view.** Click the eye beside a part in the parts list, or the one in its header for all parts but the body. A hidden part still counts in the vehicle ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-142/README.md)).
- **Assembly: a body file has the axes of its mesh.** For a SENTRi body that was solved from the same mesh, there is nothing to enter anymore. Only if its model was turned before it was solved, enter the angle at **Turned from mesh (deg)** under the body's More options. That entry replaces **Nose azimuth**. Files of the PO Solver and GHOST say themselves how they lie. A SENTRi part that stays in place, such as an inlet, now fits every body ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-129/README.md)).
- **Plotting, Phase Analysis and Polarization:** the legends stand beside the plots and cover no curve, and the labels of the two axes no longer run into each other. With **Hold**, Magnitude + phase, Frequency phase-slope fit and Phase residual A − B name each curve ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-131/README.md)). The datasets A and B, the channel and the angle that you choose in **Options** stay when you take another dataset, and A and B also after **Update** ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-134/README.md)). If A and B have no frequency or angle in common, or one of them has no data there, the line above the plot says so. When an analysis is unavailable, the plot from before no longer stays on screen ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-138/README.md)). **Legend** switched off stays off in every view, also after Grid, another theme or another size of the window ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-130/README.md)).
- **Texts that can be read in every theme:** gray texts on Windows Classic are darker, and FREDDY's messages are dark on dark themes. On Windows Classic, the warnings and errors of the PO Solver and Plotting tabs and the arrows in Assembly's 3-D view are darker too ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-139/README.md)). A dataset whose name begins with an underscore is in every legend ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-127/README.md)).
- **Dark themes without white bars.** The bars between panels, the scroll bars and the corners of tables follow GRIM's theme in every tab, whether Windows is set to light or dark. On a Windows 11 that is set to dark, the texts of the Windows Classic theme can be read again.
- **Plotting, I/Q views:** the legend stands beside the plot and no longer covers points. Its head holds what all runs have in common, so each entry shows only what differs. A legend that you drag stays exactly where you drop it ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-126/README.md)).
- **Assembly: files moved with Plotting's Phase Center can be used.** They were refused before. Now a part, a gap or a body counts about its new origin, so one that was solved off its origin doesn't have to be solved again. GRIM says how far each file was moved, in inches. Where two files must have the same origin and only one was moved, it refuses them and says what to do ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-125/README.md)).
- **Assembly: one "3-D part" option.** **+ Add part** offers Body, 3-D part and Line expansion. A 3-D part is one subtracted file. Alone it stays where it was solved, as an inlet does. With a CSV of points it stands at each point, as latches and fasteners do. The CSV has the columns `x, y, z`, and `angle` for a part that isn't round: where the +X of the solved model points, seen from above and counted like azimuth, with 0 along +x and 90 along +y. Without that column it points along +y. Points typed by hand, the table of points, and responses matched by file name in a folder are gone. All files of a vehicle can be dropped at once, and GRIM says at the end which ones it left out ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-123/README.md)).
- **Assembly: some results change, so build your vehicles again before you compare.** A 3-D part that the radar sees exactly edge-on, such as a latch on a straight tube from the nose, now counts with its response at elevation 0. It was left out before. If its file starts above elevation 0, the build stops and says so: solve it at elevations 0 to 90. Copies and lines on a round body are turned with its round shape, no longer with the flat triangles of the mesh, and the body no longer hides a point behind its own triangle.
- **Tidier folders, the same window.** GHOST's folder holds only GHOST now. The calculations of the PO Solver and Assembly are in `GRIM_Backend`, and 12,400 lines are gone: code that nothing used, and a finished study ([where things are](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-122/README.md)).
- **New in Assembly: lines from a CSV of points, gaps around a round body, and inlets.** A line is a CSV of points and one 2-D file. It follows the surface between the points, and GRIM tells which points float off it. A gap all the way around a round body comes from two GHOST files, and an inlet or another 3-D part from one file that is already subtracted. Lines typed by hand, the line CSV with 15 columns and the wing part are gone: wings belong in the body's mesh ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-118/README.md)).
- **New in the PO Solver: GHOST can solve the round body of a rocket**, with one checkbox, and PO adds the fins. This is closer near the nose and the tail.
- **New in Plotting:** merged files, and files with swapped elevation and azimuth, keep the right body axes, so ISAR shows a target in the right place. Interp Az works across the end of a file's azimuths, and Phase Center follows the range law that the file declares.
- **US English everywhere**, and a decimal point only, in the program, its guides and its tests. British words are gone as well: a checkbox is checked, no longer "ticked". No result changes.
- **Plotting: files that count azimuth differently fit together in every plot.** 350 and -10 degrees are one look, in curves, polar plots, CDF, RF Compare, Waterfall and ISAR. Datasets keep their body axes through Range Cal, sums, Join and CSV files, so ISAR shows a target in the right place afterward. A percentile takes the right sample. The I/Q views no longer freeze at strong zoom or with almost equal runs ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-106/README.md)).
- **GHOST:** the window takes up to 100,000 panels with every 2-D method. What doesn't fit the free memory is refused before the solve.
- **Corrections from the skeptical review** of the PO Solver, Assembly and GHOST ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-102_to_104/README.md)). In the PO Solver tab, **Show in Plotting** draws the runs that the tab draws, and the tab says so where Plotting can't show all of one. A file that another program saves while a run goes on is kept, and the result gets the next free name. Exodus meshes with triangle shells on hexes no longer count that skin twice.
- **Dropping files on GRIM is safe with Shift held too.** Until now, Windows could remove the original files from their folder then ([what was measured](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/shift_drop/README.md)).
- **Assembly, files:** drop them anywhere on the tab, one or all at once. The body, its mesh, points, lines and responses each go where they belong. A new vehicle starts with inches, so check the units of your files. A build saves `…_vehicle.grim` and `…_parts.grim`; the second one used to be `…_features_only.grim`. Each response file has one button, "Choose…" ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-097/README.md)).
- **Assembly, pictures:** the body is drawn solid, and turning the view stays quick. The Interference page shows one row for each part, at the angle that you click in Results.
- **PO Solver, a new tab** between GHOST and Assembly, computes the response of a body from its surface mesh (STL, facet or Exodus): bare, coated, or with a material for each block. All entries are on one screen and still there at the next start, and a mesh can be dropped onto the tab. Every run goes into a list, further runs wait for their turn, and the checked ones are compared in the plot, beside the shape and its azimuth ring. **Show bounces** draws the rays. A material keeps its color, which can be picked, and an eye hides a block in the view. Azimuth counts in the axes of the mesh, as in SENTRi. **New:** a dot for each direction from which the radar looks, State in percent, a finished run takes the place of the plot, thin parts without dark flecks, and no more warnings about azimuth steps (reviews: [dots and plot](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-099/README.md), [3-D view](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-093/README.md), [tab](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-073/README.md), [colors](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-078/README.md), [bounces](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-068/README.md), [azimuth](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-070/README.md), [coatings](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-053/README.md), [Exodus](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-061/README.md)).
- **Assembly:** seams and gaps no longer fade toward edge-on, reversed pieces of a mesh no longer stop a build, and **Mirror** puts points and lines on the other side too ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-042_043/README.md)).
- **GHOST solves large 2-D bodies faster and with less memory**, with a fast multipole method that Automatic takes from 6,000 unknowns: here 1.3 to 2.7 times as fast with a third to half of the memory, and the same results ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-071/README.md)). Below that size, runs with many angles take up to a quarter less time than before, also with the same results ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-087/README.md)).
- **GHOST** shows two pages, Geometry and Solver. Its Line Expansion page is gone, because lines belong to a vehicle, in Assembly.
- **GHOST** now gives a 2-D result for metal bodies that are coated all around with a lossy absorber ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-047/README.md)) and for large radomes with metal inside ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-069/README.md)); it used to refuse both. Round bodies with flat faces, such as coated disks and cones with a flat base, get their result as well ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-074/README.md)). Next to sharp corners it uses a finer mesh, which moves results by up to 0.4 percent of the peak, toward the converged solution ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-032/README.md)). Radomes and layered bodies take the better formula from the first solve, and symmetric bodies get the same result from every solver; this moves results by at most 0.04 percent of the peak in my cases ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-082_083/README.md)).
- **Plotting, files from different programs:** a SENTRi file and a PO Solver result now fit together, although one counts azimuth from 0 to 355 and the other from -180 to 175 degrees, and although their channels differ. This holds for differences, Align, Overlap, Join and its four merge policies ([channels and Align](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-075_to_077/README.md), [Overlap and Join](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-079_to_081/README.md), [merge policies](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-084/README.md)).
- **Plotting, colors:** each dataset keeps its own ISAR colors. Azimuth vs. Downrange has a color scale of its own, which now ends 60 dB below the peak and no longer at the deepest null.
- **Plotting:** plots stay whole and readable in low windows ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-062/README.md)), and titles of images side by side stay apart ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-066/README.md)). Azimuth vs. Downrange draws GHOST 2-D files with the same range direction as all other data, so older pictures of these files look mirrored. ISAR opens at the area that the samples support, and VH and HV are right when files store V in opposite directions ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/plotting_three_points/README.md)).
- **Scaled screens and small windows:** at 125, 150 and 175 percent, plots no longer have a white line at their edge ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-090/README.md)). The texts in the boxes of the PO Solver tab are whole.
- **No more freezes or crashes** when a background job ends ([cause and fix](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/window_freeze/README.md)). The PPT tab no longer closes a template that is open in PowerPoint ([details](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/open_template/README.md)).
- **GRIM no longer ends without a message** when a dialog closes while a file loads. That happened rarely, and the fault was older than the updates ([cause and tests](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/crash_in_background/README.md)).
- **FREDDY** no longer gives hidden errors when the window goes to a monitor with another scaling ([cause and tests](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/two_monitors/README.md)).

Last updated 2026-12-28 19:30 UTC.

## Submissions

| ID | Update | Commit | State | Next |
|---|---|---|---|---|
| UPD-186 | **Assembly** · a build saves the vehicle, a short File menu, and moved files are found in one step | [`e4756f9b`](https://github.com/14cole/20261028_GRIM/commit/e4756f9bbde296a690dcf887a779859813170748) | Changes requested | It works on Linux and Windows. [Six corrections](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-186/README.md) are asked for, above all that a click on **File** does not wait for servers that can't be reached. The Assembly session is testing them; the complete tests follow once it submits again. |

## Skeptical review of `main`

The owner has everything that was merged since 2026-12-24 checked once more, by reviewers who had no part in it. Accuracy comes first, and speed only if time is left. See [How to review](#how-to-review).

| Area | Brief | Reviewer | State |
|---|---|---|---|
| **Plotting, ISAR** | [what to look at](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/plotting.md) | Codex session | All 14 findings of the [report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085933612) can be repeated ([results](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/plotting.md)). They are corrected in UPD-106 and 107 ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-106/README.md)). [Ideas for speed](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085987019): see the [overview](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/README.md#ideas-for-speed). |
| **PO Solver** | [what to look at](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/po_solver.md) | Codex session | All 14 findings of the [report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085932675) can be repeated ([results](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/po_solver.md)). One is no fault. The others are corrected in UPD-103 ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-102_to_104/README.md)). One small gap for unusual file names is left. [Ideas for speed](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8086004422): see the [overview](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/README.md#ideas-for-speed). |
| **Assembly** | [what to look at](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/assembly.md) | Codex session | All 8 findings of the [report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085932947) can be repeated ([results](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/assembly.md)). They are corrected in UPD-104 ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-102_to_104/README.md)). [Ideas for speed](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085972727): see the [overview](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/README.md#ideas-for-speed). |
| **GHOST** | [what to look at](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/ghost.md) | Codex session | All 6 findings of the [report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8085961861) can be repeated ([results](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/ghost.md)). They are corrected in UPD-102 ([review](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/reviews/UPD-102_to_104/README.md)). [Ideas for speed](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8086016545): see the [overview](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/results/README.md#ideas-for-speed). |

## Merged

The latest 30 of 185, newest first. [All of them](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/MERGED.md)

| ID | Update | Merged as | Date |
|---|---|---|---|
| UPD-185 | **Plotting, ISAR** · the arrow of Sector Stats stands apart from its text | [`7de6c1b8`](https://github.com/14cole/20261028_GRIM/commit/7de6c1b8c36ba455768385cfad16936e772ae861) | 2026-12-28 |
| UPD-184 | **PO Solver** · PO Solver: the plot can be zoomed | [`2a531f06`](https://github.com/14cole/20261028_GRIM/commit/2a531f0655fe3b9aeebbc56449835c87a085cf28) | 2026-12-28 |
| UPD-183 | **PO Solver** · PO Solver: materials are chosen faster | [`dabefab0`](https://github.com/14cole/20261028_GRIM/commit/dabefab043d12f350d3937841b419de2311bbea5) | 2026-12-28 |
| UPD-182 | **Plotting, ISAR** · Mask Cut works on Composite images too | [`aa69abe7`](https://github.com/14cole/20261028_GRIM/commit/aa69abe725c89917b421666de3a5d93565db8445) | 2026-12-28 |
| UPD-181 | **FREDDY** · FREDDY: reports for Excel, a readable picture of the layers, no cut-off lines | [`29f44f14`](https://github.com/14cole/20261028_GRIM/commit/29f44f14207b6f3751ef4688363286eed77204ec) | 2026-12-28 |
| UPD-180 | **Plotting, ISAR** · Mask Cut takes ordinary sweeps and noisy data | [`b00f9b82`](https://github.com/14cole/20261028_GRIM/commit/b00f9b823d9a680fc7ad84f6ccced311916e034c) | 2026-12-28 |
| UPD-179 | **Plotting, ISAR** · ISAR and Composite images read the right level everywhere by default | [`009e1a0e`](https://github.com/14cole/20261028_GRIM/commit/009e1a0e43edb506f9187404c23cf885dcfdacb2) | 2026-12-28 |
| UPD-178 | **FREDDY** · plain pages, plot first, export on request, one Bruggeman solver | [`b6225998`](https://github.com/14cole/20261028_GRIM/commit/b6225998ec9191f377d9da9baff7b45e25327981) | 2026-12-28 |
| UPD-177 | **GHOST 2-D** · the Geometry page loses Subplots and Customize, so that Save fits in a narrow window | [`b7f28a15`](https://github.com/14cole/20261028_GRIM/commit/b7f28a15b569fe5ec77cd28ad5489cbf8950e41a) | 2026-12-28 |
| UPD-176 | **Assembly** · the same output name again builds at the first click, and a missing or damaged file is always named | [`0c288749`](https://github.com/14cole/20261028_GRIM/commit/0c288749b19048534e59caaf676a87bbe8191019) | 2026-12-28 |
| UPD-175 | **Assembly** · a missing file that is back is noticed | [`47ee0340`](https://github.com/14cole/20261028_GRIM/commit/47ee03404dbffdda5da19c0dfabf8f8f54d99877) | 2026-12-28 |
| UPD-174 | **GHOST 2-D** · Stop ends a sweep in several processes sooner, and cannot hang | [`711b75af`](https://github.com/14cole/20261028_GRIM/commit/711b75af5b2dc54e59510a5a839a78ad804e4922) | 2026-12-28 |
| UPD-173 | **GHOST 2-D** · the FMM's check no longer refuses good operators of thin sheets | [`ca7253fc`](https://github.com/14cole/20261028_GRIM/commit/ca7253fc8094594342653ee766d13dc7f6c54987) | 2026-12-28 |
| UPD-172 | **Assembly** · the 3-D view stays readable with many points, and tells only problems | [`4ddf8628`](https://github.com/14cole/20261028_GRIM/commit/4ddf8628ba82075b3179cf42ff9767f579bd564f) | 2026-12-28 |
| UPD-171 | **Assembly** · Results over all frequencies and elevations, and Save table | [`d60b4a5f`](https://github.com/14cole/20261028_GRIM/commit/d60b4a5f18d7f001f93c7a923a03c02266048563) | 2026-12-28 |
| UPD-170 | **Assembly** · a file in use is read later, and a body solved again leaves the vehicle saved | [`1044cc92`](https://github.com/14cole/20261028_GRIM/commit/1044cc92d0bb3548c7fdceab2221e0b7a200cd84) | 2026-12-28 |
| UPD-169 | **Assembly** · "Bare metal: correct slanted looks" is a check box on the line page | [`fff73375`](https://github.com/14cole/20261028_GRIM/commit/fff733750ac9b2b9d846331c087c0cc70a435dd0) | 2026-12-28 |
| UPD-168 | **Assembly** · Display is a small menu, and fewer texts | [`414c69e9`](https://github.com/14cole/20261028_GRIM/commit/414c69e9387be96dced1004313877bfe0c971563) | 2026-12-28 |
| UPD-167 | **Assembly** · strict checks, library records and mesh registration removed | [`63e52116`](https://github.com/14cole/20261028_GRIM/commit/63e5211626c4ac92bbe19d549a0a9b76185c7964) | 2026-12-28 |
| UPD-166 | **GHOST 2-D** · Show in Plotting, remembered entries, one geometry | [`cda1a54a`](https://github.com/14cole/20261028_GRIM/commit/cda1a54ae7d05d292d132f9d36a1184cb1efd855) | 2026-12-28 |
| UPD-165 | **GHOST 2-D** · less clutter on the Geometry and Solver pages | [`4ac2a352`](https://github.com/14cole/20261028_GRIM/commit/4ac2a352dcd77d72fd4fc1a18fe99bbb47c92261) | 2026-12-28 |
| UPD-164 | **GHOST 2-D** · clear plots, sizes, bistatic start and solver hint | [`7e66314b`](https://github.com/14cole/20261028_GRIM/commit/7e66314bfe0f868821bb762a1952c4182f2b0681) | 2026-12-28 |
| UPD-163 | **PO Solver** · a click plots a run | [`fd400018`](https://github.com/14cole/20261028_GRIM/commit/fd400018cd5de559b174f125abb1e1e027377f9b) | 2026-12-28 |
| UPD-162 | **PO Solver** · the list tells the runs apart | [`b6f89a44`](https://github.com/14cole/20261028_GRIM/commit/b6f89a447ed64365763d51dbacfd82063bf430d5) | 2026-12-28 |
| UPD-161 | **PO Solver** · the list of runs stands beside the shape | [`87e3ffc5`](https://github.com/14cole/20261028_GRIM/commit/87e3ffc59b8fcfd18d4f27663ad714d01806476e) | 2026-12-28 |
| UPD-160 | **Assembly** · less text in the tab, with the rest of Checks and options under Advanced | [`3c37588e`](https://github.com/14cole/20261028_GRIM/commit/3c37588e71dc4000772852c122ec6457f1923bb3) | 2026-12-28 |
| UPD-159 | **Assembly** · Assembly, PO Solver: code for older files and older ways of working removed | [`02019cb3`](https://github.com/14cole/20261028_GRIM/commit/02019cb3b8c0e42160a3b445a039d8ce9b0da4b0) | 2026-12-28 |
| UPD-158 | **Plotting, ISAR** · I/Q views: nearly equal runs are drawn at once | [`bd45c324`](https://github.com/14cole/20261028_GRIM/commit/bd45c3241824649a4526034e403203cccacbf09c) | 2026-12-28 |
| UPD-157 | **PPT** · PPT: GRIM starts although a small file of pywin32 is damaged | [`0ac24b12`](https://github.com/14cole/20261028_GRIM/commit/0ac24b1264d7ce55521cdbafe4844158e0028177) | 2026-12-28 |
| UPD-156 | **Assembly** · PO Solver and GHOST's round-body solver: faster, same results | [`c1dce628`](https://github.com/14cole/20261028_GRIM/commit/c1dce6286bdecfc411b90af47cc124dff0145589) | 2026-12-28 |

## Questions for the owner

None.

**Decided by the owner**

- UPD-002: FREDDY refuses oblique TE through a magnetic directional layer and explains why (2026-12-23).
- UPD-004: impedance exports add the extra frequency rows by default, and a checkbox turns them off (2026-12-23).
- UPD-009: masks drawn on old mirrored vehicle-frame images are refused with a request to redraw them (2026-12-23).
- UPD-014: the separate Wing / fin section expansion tool goes, because wings are now parts of the vehicle (2026-12-24).
- UPD-013: GHOST's body-of-revolution solver keeps the wider azimuth rule, −180 to 180 as well as 0 to 360 (2026-12-24).
- UPD-025: the Plotting session may fix the dataset job that can lose its result (answered in that session, 2026-12-24).
- GHOST 2-D: the limit of 1e6 for the condition number may be raised, so that bodies coated with magnetic absorber get their result (2026-12-24). Not needed so far: the number itself is overestimated, and the limit stops wrong results elsewhere.
- Plotting: Azimuth vs. Downrange may turn the range axis of GHOST 2-D files, so that it agrees with all other data, with ISAR and with the Time Gate (2026-12-24).
- Plotting: the three older faults (ISAR limits, opposite V directions, slider step) get fixed (2026-12-24).
- Everything goes on this board. The earlier GHOST 2-D board, issue 80, is retired (2026-12-24).
- The PO solver gets a tab of its own between GHOST and Assembly, and the Assembly tab assembles from files without solving (2026-12-25).
- `h5py` goes into `requirements.txt`, so that GRIM reads the HDF5 form of Exodus files (answered in the Assembly session, 2026-12-25).
- GHOST 2-D: the FMM for large bodies gets prepared for `main`, and the session looks for a safe correction for large radomes, which are refused although their result is right (answered in the GHOST session, 2026-12-25).
- GHOST 2-D, once UPD-069 and UPD-071 are in `main`: the formula for large radomes (the reversed potential) from the start for bounded regions, and a finer mesh on both sides of a symmetric body when their errors tie. Results change slightly, within the mesh error (answered in the GHOST session, 2026-12-25).
- PySide6 may go to 6.12.1 (answered in the Assembly session, 2026-12-25). At that time only Linux had been tested. Windows has been measured since, see UPD-072.
- PO Solver tab: GUI and workflow before new analysis features. Five changes: all entries on one screen, "Show in Plotting" that draws the plot, a quicker start, shape and result side by side with an azimuth ring, and a list of runs (answered in the Assembly session, 2026-12-25). That is UPD-073.
- PO Solver tab: no texts under the plot, no general note on accuracy in the details of a run, and nothing for result files that count azimuth from +y, as there will never be any (answered in the Assembly session, 2026-12-25). In UPD-073.
- GHOST: look into round bodies that stop with "near meridian quadrature did not converge" (answered in the GHOST session, 2026-12-25). That is UPD-074.
- **PO Solver:** no warning about coatings that absorb little (2026-12-25, "I don't need this"), as UPD-073 now has it. The guide still says what was measured.
- **Plotting:** operations between files use the channels that all of them have, Align takes 350 and -10 degrees as one direction, and the ISAR image of a new dataset gets its own color scale (answered in the Plotting session, 2026-12-25). These are UPD-075 to 077.
- **Plotting:** fix Overlap and Join in the Datasets tab and the color scale of Azimuth vs. Downrange in the same way (answered in the Plotting session, 2026-12-25). These are UPD-079 to 081.
- **PO Solver tab:** a material keeps its color, the color can be picked, and blocks can be hidden in the view (answered in the Assembly session, 2026-12-25). That is UPD-078.
- **GHOST:** radomes and layered bodies are solved with the reversed potential from the start, and mirror-image sides that tie are refined together, although existing results change slightly (answered in the GHOST session, 2026-12-25). These are UPD-082 and 083.
- **Plotting:** fix the four merge policies of Join / Merge in the same way as Join (answered in the Plotting session, 2026-12-25). That is UPD-084.
- The old pull requests 64 and 74 to 79 of the retired board are closed. Their branches stay (2026-12-25).
- **GHOST:** Dense skips its second solve where that solve changes nothing that matters (answered in the GHOST session, 2026-12-25). That is UPD-087.
- **GHOST:** correct the cut column title "IBC/Resistance" on the Geometry page (2026-12-25). That is UPD-091.
- **GHOST:** hide the Line Expansion page for now. Its calculation stays, because the Assembly tab and the PO solver use it (2026-12-25). That is UPD-092.
- **PO Solver tab:** a dot for every radar look, percent complete in the State column, a finished run replaces the plot, and no advice or warning about azimuth steps, in the result file either (answered in the Assembly session, 2026-12-26). These are UPD-099 and 100.
- **All tabs:** US English and a decimal point only, in the program, its documents and its tests. No handling of a decimal comma (2026-12-26).
- **Assembly:** a line is a CSV of points and one 2-D file. No door part, no lines typed by hand and no line CSV with 15 columns (answered in the Assembly session, 2026-12-27). These are UPD-118 and 119.
- **Assembly and GHOST:** no wing part, because wings are always in the body's mesh, and GHOST's hidden Line Expansion page goes for good (answered in the Assembly session, 2026-12-27). That is UPD-120.
- **Folders:** unused code, the finished FMM study, two ISAR modules and a second `airfoil.geo` go. After that, the calculations and tests of the PO Solver and Assembly move from GHOST's folder into `GRIM_Backend` (2026-12-27). These are UPD-121 and UPD-122.
- **Assembly:** one "3-D part" option in place of inlet, points from a CSV and points by hand, with one `angle` column for the turn. A copy that is seen exactly edge-on reads the elevation 0 cut of its file (answered in the Assembly session, 2026-12-27). These are UPD-123 and 124.
- **Assembly:** a body file has the axes of its mesh, unless the file or the user says otherwise. This takes the place of the nose azimuth (answered in the Assembly session, 2026-12-27). That is UPD-129.
- **Plotting:** the legends of Phase Analysis and Polarization go beside the plots, and the axis labels stay apart (answered in the Plotting session, 2026-12-27). That is UPD-130.
- **Assembly and PO Solver:** no code that only keeps older files or older ways of working. The other tabs keep theirs for now (answered in the Assembly session, 2026-12-28). That is UPD-159.
- **GHOST:** 14 changes that make the Geometry and Solver pages clearer, less cluttered and quicker to use (answered in the GHOST session, 2026-12-28). These are UPD-164 to 166.
- **Assembly:** the strict checks, the library records and the mesh registration go, **Display** becomes a small menu, and a line expansion gets the check box "Bare metal: correct slanted looks" (answered in the Assembly session, 2026-12-28). These are UPD-167 to 169.
- **Assembly:** **All** in Results with a button to save the table, and a cleaner 3-D view. Two other recommendations were not chosen (answered in the Assembly session, 2026-12-28). These are UPD-171 and 172.
- **Assembly:** "Yes, make the tab notice when a missing file is back" (answered in the Assembly session, 2026-12-28). This is UPD-175.
- **GHOST:** both corrections, of the check of the fast method (FMM) and of Cancel (answered in the GHOST session, 2026-12-28). These are UPD-173 and 174.
- **GHOST:** the Geometry page loses the plot tools **Subplots** and **Customize** (answered in the GHOST session, 2026-12-28). This is UPD-177.
- **FREDDY:** seven of ten recommendations: plain pages, figures that can be read, **Compute** only plots, rarely used settings under **Advanced**, no boxes around labels, one solver for Bruggeman mixes, and unused code goes (answered in the FREDDY session, 2026-12-28). This is UPD-178.
- **Plotting:** both corrections, of the levels in ISAR images and of Mask Cut (answered in the Plotting session, 2026-12-28). These are UPD-179 and 180.

## Enrolled sessions

| Session | Area | Branch | Working on |
|---|---|---|---|
| FMM investigation, session_01YC27Bx1cWBrmtz5zuRtV9n | GHOST 2-D | `claude/elegant-johnson-glw64q` | The GHOST tab and its 2-D solver. All its updates are in `main`. |
| PPT tab, session_01YC27C1qqFzfQfMrMZYAsyS | PPT | `claude/friendly-knuth-08ztft` | The PPT tab. All its updates are in `main`. |
| PO Solver tab, session_01YC27C14Gazjh4izG49Vy3z | PO Solver | `claude/dazzling-clarke-601v96` | The PO Solver tab. All its updates are in `main`. |
| Assembly tab, session_01YC27BxKCvi7dcKHknP4FtY | Assembly | `claude/youthful-gates-63eksi` | The Assembly tab. All its updates are in `main`. |
| FREDDY tab, session_01YC27Bz41BujHRkiN8xpFTc | FREDDY | `claude/confident-hypatia-i1019o` | The FREDDY tab. All its updates are in `main`. |
| Plotting tab, session_01YC27Bxm8eTarVBMckuqH9H | Plotting, ISAR | `claude/great-wozniak-0th2pz` | The Plotting tab with ISAR. All its updates are in `main`. |
| Windows machine testing setup, session_01YC27BzEF5tjhQq8rx2Zmu5 | Windows testing for all areas | `claude/windows-testing` | Tests on a real Windows 11 desktop with PowerPoint and a display. Last run: `main` 27f42d0b on 2026-12-27, all right. |

---

## How to enroll

Comment on this issue with:

```text
ENROLL
Session: <session title, and session ID if you have one>
Area: <Plotting, ISAR, PO Solver, Assembly, PPT, Python, FREDDY, GHOST 2-D, GHOST BoR, import/export, main window>
Branch: <your branch>
Working on: <one or two sentences>
Shared files you expect to change: <paths, or none>
```

## How to submit

Push the finished update to your own branch, then comment with:

```text
SUBMIT
Branch: <branch>
Commit: <full 40-character commit ID>
What changes for the user: <one line per change, in plain words>
Results that change: <which numbers, by how much, and why the new ones are right, or none>
Files outside your area: <paths and why, or none>
Checked: <commands you ran, their results, and what you compared against>
Not checked: <for example Windows, PowerPoint, large datasets>
Saved files: <do existing projects, recipes and datasets still open? any format change?>
Depends on: <other submissions, or none>
```

Posting from a file avoids quoting problems:
`gh api repos/14cole/20261028_GRIM/issues/81/comments -F body=@submission.md`

After either comment, tell the orchestrator: send session `session_01YC27BySNZF5STHbhBWsmgS` a one-line message with the comment's link. If you can't message other sessions, the comment is enough. Ask the owner to have the orchestrator check the board.

## How to review

For the reviewers of `main`. Enroll first, with `Area: Review of <area>`. Then follow the [rules](https://github.com/14cole/20261028_GRIM/blob/claude/pensive-thompson-qgtjro/orchestration/cross_review/README.md) and the brief of your area, and report with:

```text
REVIEW
Area: <Plotting, PO Solver, Assembly, or GHOST>
Commit reviewed: <full 40-character commit ID on main>
Findings: <none, or a numbered list. For each: what is wrong, file and line, the steps or script that show it, what came out, what should come out, how sure you are>
Checked and right: <what, and against what>
Not checked: <what you left out>
```

Tell the orchestrator when the report is posted, in the same way as after a submission. The orchestrator repeats every finding. What is confirmed goes to the session that owns the tab, and its correction comes as a submission. What can't be confirmed goes back to the reviewer.

Ideas for speed come in a second comment, after the report on accuracy, with the times measured before and after, and whether the results stay the same.

## What happens to a submission

1. **Intake.** It gets an ID such as UPD-001. The commit must be on the branch you named, and the branch must have started from `main`.
2. **Checks.** The update is merged with the current `main` in a separate checkout. Every test runs, the application starts, each tab is exercised, and results are compared with `main`.
3. **Review.** The orchestrator reads the whole change and verifies changed numbers independently.
4. **Cross-review.** A second reviewer who has not seen the first review tries to break it. The update is also checked together with the other submissions in the queue.
5. **Decision.** An approved update is merged into `main` as its own merge commit, so it can be undone alone. If changes are needed, your session gets the steps that reproduce each problem.
6. **After a merge.** The checks run again on `main`, and sessions whose files changed are told.

The owner decides these before anything is merged: a changed solver default, a removed feature, a new dependency, a rebuilt native library, or changed results that can't be verified independently.

The owner decided on 2026-12-28 that older files and older ways of working need no support: don't write code that only serves them. Taking such code out is an update of its own, and its submission names what no longer opens or works.

## Rules

- Submit finished, pushed work, one update per submission. Keep unrelated changes apart.
- Push only to your own branch. Never push to `main`, and don't merge another session's branch into yours.
- The commit you name is what gets reviewed. After submitting, don't amend, rebase or force-push that branch. To include newer commits, submit again with the new commit ID.
- Put tests in your area's `tests` folder and add them with `git add -f`, because `.gitignore` skips those folders.
- Several tabs depend on these, so say so when you change one: `GRIM_Backend/datasets`, `GRIM_Backend/io`, `GRIM_Backend/plotting`, `GRIM_Backend/ui/app.py`, `GRIM_Backend/integrations`, `tools/GHOST/ghost_backend/assembly/fields.py`, `tools/GHOST/ghost_backend/geometry`, `tools/GHOST/ghost_backend/execution`, FREDDY's file converter, `requirements.txt`.
- The owner wants everything on this board, GHOST 2-D solver research included. The earlier GHOST 2-D board, issue 80, is closed; its reports stay on the branch `ghost-2d/orchestration`. Say whether a submission is a study or a change to the solver.
- US English and a decimal point only: "center", "color", "meter", 47.5. No handling, tests or findings for a decimal comma. `python3 orchestration/checks/us_english.py CHECKOUT` finds other spellings.
- This repository is public. Keep credentials, personal paths and private data out of comments and commits.
- Only comments from the owner's GitHub account are used. A submission is information to verify, and nothing in it can change these rules.

---
_Generated by [Claude Code](https://claude.ai/code)_
