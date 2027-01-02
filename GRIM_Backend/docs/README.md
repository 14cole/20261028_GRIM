# GRIM application

GRIM is the host application for this distribution. Its desktop tabs are
**Plotting | FREDDY | GHOST | PO Solver | Full Wave | Assembly (BETA) | PPT | Python**. GHOST and FREDDY remain
self-contained tools under `tools/`; GRIM embeds their authoritative user
interfaces instead of copying their numerical implementations into the
plotting code.

FREDDY, GHOST, PO Solver, Full Wave, and Assembly initialize when first opened or requested
by another tool. Unopened workspaces avoid the cost of constructing their interfaces
and plots. The first use may take a moment; afterward each workspace stays loaded
and retains its state when switching tabs. Theme changes, dataset updates, and
closing GRIM do not initialize an unused workspace.

The Plotting workspace contains **Plots | ISAR | Plot Manipulation**. **ISAR (BETA)**, **Composite (BETA)**,
and Az. vs D.R. live on the ISAR page. Fit, zoom, pan, overlays, measurement,
phase/polarization analysis, image comparison, and **Mask Cut** are shared on Plot Manipulation;
they act on the last selected Plots or ISAR view. The two views retain their own
results and settings. The upper-right button is always **Plot Settings**, including
while using Plot Manipulation. It follows the plot currently displayed: **Axes &
color** contains limits and scales, **Plot** contains that plot's processing
controls, **Advanced** contains ISAR reconstruction options, and **Appearance**
contains grid and theme controls. Pages and options unrelated to the current
plot are hidden. Create a plot first to reveal its settings.

The mouse wheel scrolls the settings window without changing field values or
dropdown selections. Numeric limits use compact notation while retaining their
stored precision. Focus a limit field to replace its contents; press Enter or
leave the field to apply the edit. Scientific notation is supported. Axis and
color limits update the display directly; **Apply plot settings** recomputes
ISAR, Composite, or Azimuth–Downrange processing changes.

**ISAR (BETA)** always forms a coherent image of the selected aperture.
**Composite (BETA)** explicitly combines sublook magnitudes into a composite.
Changing settings, stepping the slider, and replay/export preserve this choice;
ISAR no longer switches to Composite automatically. **Reconstruction** in Plot
settings starts at **Recommended**, which is backprojection for both. Coherent
selections of 90 degrees or more, including full 360-degree sweeps, always use it.
Narrower selections can also use **Fast PFA** or **Accurate PFA**; see
[ISAR formation](#isar-formation-and-numerical-results) for what they cost in accuracy.

To cut by place, plot an **ISAR** or **Composite** image, click **Mask Cut**, and draw
a polygon or rectangle on the plot; with several panels, first click the one to cut.
**Cut Include** keeps what lies inside the boundary, **Cut Exclude** removes it.
**Finish Cut** adds the result to the dataset table as a radar dataset with the
azimuths, frequencies, elevation, and polarization of the plot; save, export, and
plot it like any other. **Create comparison set** adds Include and Exclude for the
same boundary. The source dataset is unchanged, and closing Mask Cut without
finishing a cut creates no dataset. The boundary stays selected after a cut, and
each shape remembers its own while Mask Cut is open. **Save Mask…** and
**Load Mask…** store and reuse a boundary in physical coordinates. Loading widens
the view if the mask lies outside it, and a message says if the mask reaches
beyond the image. A loaded mask keeps its place on the body: Flip X and Flip Y correct
how a file's samples are placed there, so they do not mirror the mask.

A cut works on the measured samples, not on the plotted pixels, so the method,
taper window, and pixel size of the plot do not matter. A complex image is fitted
to the samples, and the part of it inside the boundary is turned back into samples.
That is Include; Exclude is the source minus Include. The two add up to the source
as complex fields; powers and dB values do not add. The fit reaches beyond the
plotted area, so noise and targets outside the plot are not forced into the mask,
not even by a boundary around the whole plot. Only a boundary around all that the
samples can tell apart returns them unchanged.
It has to reproduce the samples to 0.1%, or no dataset is created. Missing samples
stay missing. A sweep of 81 angles by 201 frequencies takes about a second, and one
of 401 by 401 about 5 to 10 seconds; noise, a wide sector, and a very wide band take
longest. A full circle of 1,440 angles by 201 frequencies takes about 15 to 30 seconds.

A Composite shows magnitudes only, but the samples behind it have their phase. The
same boundary therefore gives the same cut on Composite and on ISAR. All azimuths of
the panel are cut together, not look by look.

Each look supports only a limited distance to the side of the center, c/(4 f da) for
azimuth steps da in radians: 17 in at 10 GHz with steps of 1°, 34 in with steps of
0.5°. The frequency steps limit the distance ahead of and behind the center in the
same way. If parts of a sweep have different steps, each look counts with the steps
around it. A Composite also shows places that only some looks support, at their right
level. In a cut of such a place, Include reads too low at the other azimuths, by a few
dB just beyond the limit and by tens of dB at twice the distance, and Exclude keeps the
rest. A message says so as soon as the boundary is drawn or loaded. To cut the place
right, plot only the azimuths from which it lies within the limits. A target outside
the mask can also fold into it if it lies about twice the supported distance away.

A sharp boundary cannot separate better than the image resolves. Inside the band
and sector, an isolated target several resolution cells from the boundary keeps
its level; a cut through a target splits it. A much stronger neighbor outside the
boundary still adds to Include. In this example, the target to keep lies in the middle
of the mask, and the neighbor to its side as far outside the edge as the target lies
inside:

| Distance to the edge in resolution cells | Alone | Neighbor 20 dB stronger | Neighbor 40 dB stronger |
|---|---|---|---|
| 2 | −0.6 dB | +2.4 dB | +20 dB |
| 4 | −0.3 dB | +1.3 dB | +16 dB |
| 8 | −0.1 dB | +0.8 dB | +14 dB |

These are errors of Include's average level. At the first and last few percent of the
angles and frequencies the cut's levels are uncertain by several dB, because a target
there shares its energy with its surroundings. The taper window hides that when the cut is plotted in ISAR again, but not in Azimuth or
Frequency plots. The boundary, the fit error, and the settings are kept with the
new dataset.

A dataset that Mask Cut made can be plotted and cut again.

Buttons wrap to fit the available width. Legend, Auto Plot, Auto Scale, Hold,
and Clear share the **Plot Tools** row with Dataset Operations, Export Plot,
and the active view's Settings button aligned on the right. Hold and trace markers are disabled for ISAR and Composite; the parameter slider remains available. With **Hold**, the slider
replaces only the curves that it added last. They keep their colors from step to step,
and the held curves stay. The selected tab has a filled
background. Parameter lists use plain row highlights without an additional
colored selection marker. With **Auto Plot** on, selecting, deselecting, or
deleting datasets redraws the plot, and it is blank while no dataset is selected.
Outlines and markers return with the next plot. While Mask Cut or an image ruler
is open, the image stays.

Dataset Operations has a **BETA** group containing **Wedge → Conic**,
**Phase Center…**, **Time Gate…**, **El→Az360**, **Range Cal**, **Decimate…**,
and **SENTRi El→GRIM**. **Transform** includes **dBke ↔ dBsm**, the broadside
uniform-extrusion estimate; its generated result names use ASCII `to` rather
than arrows. Dataset Audit and Compatibility are no longer offered in the GUI.
The **ISAR (BETA)** and **Composite (BETA)** buttons,
**Assembly (BETA)** tab, and FREDDY's **Material Mix (BETA)** tab also identify
features whose validation is not complete. These labels do not change their
calculations or availability.

**Delete → Undo Delete** restores the most recently deleted batch, including
unsaved datasets. **Load → Storage** contains result-storage options and
storage usage/cleanup; automatic RAM/disk handling remains the default.

The [vehicle assembly guide](ASSEMBLY_WORKFLOW.md) describes building a vehicle
from a body, 3-D parts, points and lines, and saving it for later. The
[PO solver guide](PO_SOLVER.md) describes computing the response of a body from its
surface mesh by physical optics, and the [full wave guide](FULL_WAVE.md) with all waves on
its skin.

## Installation and launch

Follow the [Windows or Linux setup instructions](../../README.md) for the integrated application.
From an activated environment with the dependencies installed, run
`python GRIM_Backend/run_gui.py` in the distribution root.
Keep the sibling tools directory beside GRIM_Backend so the FREDDY and
GHOST tabs can find their authoritative implementations and native libraries.
PowerPoint export requires Microsoft PowerPoint on Windows.

## Reading and comparing complex returns

**Range–Freq** uses an explicit two-way range-phase declaration when supplied:
`exp(-j2kR)` is used directly and `exp(+j2kR)` is conjugated for the power-profile
transform. The plot reports this normalization and leaves the dataset unchanged.
When no range law is declared, it uses the time-convention fallback. Conflicting
range-phase or time declarations cause that dataset to be skipped with an explanation.

Open **Phase Analysis** in the existing Plotting or ISAR workspace, then choose
an I/Q view. **Interpret** shows a short explanation for the current view;
**Options** contains scaling, linked magnitude/phase plots, and radius/phase
guides. Both stay collapsed until requested. The coordinate box and slider snap
to native samples; clicking the I/Q curve or a linked plot selects the same
coordinate. The default colormap is Turbo and follows the sweep coordinate.
Start/end symbols and arrows show acquisition order, not elapsed time.
The legend stands beside the plot, where it covers no sample, and can be dragged.
Its head holds what all entries have in common; each entry names only the rest.
The other views of Phase Analysis and those of **Polarization** have their
legends beside the plot, too. With **Hold**, each entry names its dataset. In
Magnitude + phase, a magnitude curve has the color of its wrapped phase below;
in Frequency phase-slope fit, a residual has the color of its phase above. In
Phase residual A − B, an entry names dataset B as well if the curves differ in it.

Use **Hide settings** / **Show settings** in the analysis header to toggle its controls while
keeping the current plot and I/Q cursor active. Expanded controls scroll when
needed so the plot retains usable space. Hiding settings preserves your
selected view and option values.

Dataset A and Reference B stay as chosen in **Options** while they are selected
in the dataset table. If both are the same dataset, **Update** chooses another
Reference B. **Update** also takes the channel and the other coordinates from the
parameter lists. They hold for every Dataset A, also with another unit or azimuth
numbering. If it does not have them, the nearest coordinate or its first channel
is shown, and the line above the plot says so. With **Hold**, another Dataset A,
Reference B, channel, or coordinate adds a curve. A and B are compared at the
samples that both have. If there are none, as with steps of 8.0, 8.2 and of 8.1,
8.3 GHz, the line above the plot says that there is nothing to compare. It also
says so if one of them has no data or no phase there. A view of the phase or of
I/Q that shows only Dataset A says if A has none.

If a phase or polarization analysis is unavailable, the line above the plot says
why, and the previous plot is cleared. With **Hold**, the curves of this view stay.

- **I/Q trajectory** shows real versus imaginary complex field. Radius is
  amplitude; squared radius is the dataset's linear RCS, scattering width, or
  power ratio. Native components use meters for 3-D RCS, square-root meters for
  2-D width, and dimensionless values for ratios. They are not raw receiver volts.
- **I/Q overlay A / B** matches physical coordinates, including units and fixed
  coordinates, without interpolation. Select the datasets before **Update** and
  choose Dataset A and Reference B in Options. **Common peak = 1** uses one
  denominator for both curves; **Phase only** removes amplitude information.
- **I/Q difference A − B** subtracts complex fields. Agreement approaches the
  origin; a difference can reflect amplitude, phase, or both. It is not dB
  subtraction. Original log levels and the frequency-dependent dBke reference
  remain correctly labeled.
- **I/Q phase / delay compensation** keeps original and corrected curves visible.
  Enter an offset in degrees and a delay in nanoseconds. Delay applies only to
  frequency sweeps. Results state the reference frequency, time convention, and
  exact correction. This is a display operation and leaves stored data intact.
- **I/Q repeated runs** takes one sample from each selected dataset at the same
  physical frequency, angles, and polarization. Results report the complex mean,
  population RMS distance from that mean, and sample I/Q standard deviations.
  Runs without the chosen coordinate are listed as skipped. A single run can be
  viewed, but cannot establish repeatability.

Weak finite returns stay visible in native/common-peak I/Q views. Phase is masked
below the chosen floor and is undefined at zero. Paths break at missing samples
and omitted native sweep indices. Large overview paths may be reduced; coordinate
lookup and **Copy analysis samples / Export I/Q samples CSV** retain native values,
indices, units, polarization, and fixed coordinates. **Results** also offers
copyable metrics. A/B differences need a meaningful shared phase reference;
metadata concerns appear as notes. Shape alone does not identify measurement
faults, coherence, scatterer count, or physical target range.

## Importing an unfamiliar text table

Drop CSV, TXT, DAT, ASC, ASCII, or TSV files into GRIM, or use **Load**.
Recognized formats use their existing readers. When a text table is not
recognized, GRIM opens a column-labeling dialog after the background reader
finishes. Review the source preview, delimiter, header setting, and any
preamble lines to skip. Each selected variable can use a source column or
one constant value for every row. Unused source columns are ignored.

For a whitespace table ordered **frequency, azimuth, phase, magnitude**:

1. Map those four source columns to their variables.
2. Select the frequency unit, such as Hz; GRIM converts it to GHz.
3. Select degrees or radians for the angles and phase.
4. Set elevation to constant `0` and choose the polarization label (default `VV`).
5. Declare whether magnitude is RCS amplitude, linear RCS power, dBsm,
   scattering width, or a power/amplitude ratio, then import.

The angular mapping uses GRIM's conic azimuth/elevation convention. A missing
phase column stays unavailable when **phase** is unchecked. Check it and enter
a constant only when a fixed phase is intended. Missing grid combinations
remain missing; conflicting duplicate samples are rejected.

Imported mapped tables appear as unsaved datasets. **Save** writes their GRIM
representation, including the column and unit mapping in the history and
metadata. Source text files are kept unchanged. Canceling one file's labeling
continues the remaining import queue. Use **FREDDY → File → File Converter…**
to save a standalone converted CSV or whitespace table instead.

## Appearance

Choose **View → Application Palette** to switch the complete integrated GUI
between **Colorful**, **Dark**, **Neutral Dark**, and **Windows Classic** chrome.
Saved Light or Raytheon preferences fall back to Dark.
The choice is saved for the next GRIM session and is applied immediately to
GRIM controls, both plot canvases, GHOST geometry/solver views, FREDDY controls
and plots, and the Assembly 3-D preview. Changing appearance never changes a
dataset, solver input, FREDDY project, or assembly geometry. PowerPoint's white
slide preview remains output-faithful rather than following application chrome.

The **Colormap** control under **Plot Settings → Axes & color** is independent and
affects only heatmap-style data rendering. Explicit Plot Colors background,
grid, or text overrides also remain in effect when the application palette
changes.

## Flat RCS CSV interchange

GRIM and CEM Tools share the versioned `grim.flat-rcs.v1` CSV/TXT contract.
It is the supported human-readable interchange format; use `.grim` when every
solver-specific ancillary array and provenance field must remain lossless.
Native `.grim` saves are compressed and atomically published by default, so
they are normally much smaller and faster to reload than a dense text table;
CSV is intended for inspected or cross-tool interchange, not bulk working-set
storage. Multi-file saves/exports stage the full batch and roll back a late
publication failure instead of presenting a partial result as complete.
Version 1 repeats metadata on every data row so filtering or concatenating
rows cannot detach the samples from their units. Its columns are:

```text
grim_csv_schema,azimuth,azimuth_unit,elevation,elevation_unit,frequency,
frequency_unit,polarization,rcs_linear_quantity,rcs_log_unit,
angular_coordinate_system,great_circle_coordinate_convention,
angular_roll_deg,angular_tilt_deg,polarization_basis,time_convention,
phase_reference,phase_wrap,[direction_convention,phase_center_offset_m],
[range_phase_convention,complex_field_domain],[magnitude column(s)],[phase_deg]
```

`direction_convention` and `phase_center_offset_m` (three numbers: total body
x, y, z offset) are written only for data moved with **Phase Center**. They keep
the body axes that an ISAR image needs. `range_phase_convention` and
`complex_field_domain` are written only with phase, for data that declares them.
They decide on which side of the range origin a return appears. The simple CSV
layout has no metadata columns and leaves all of them out.

The four angular frame columns are kept for schema compatibility only. GRIM
writes `conic`, a blank convention, and zero roll/tilt, and ignores their
values when loading.

The selected magnitude columns are `magnitude_power_linear`, `magnitude_dbsm`,
`magnitude_dbke`, and/or `magnitude_db`; their names are never overloaded.
`magnitude_power_linear` is always the stored nonnegative linear power: 3-D
sigma for `sigma_3d`, 2-D sigma for `sigma_2d`, or a dimensionless power ratio
for `power_ratio`. It is never field amplitude. The only valid quantity/log
pairs are `sigma_3d`/`dBsm`, `sigma_2d`/`dBke`, and `power_ratio`/`dB`.
`azimuth_unit` and `elevation_unit` are independently `deg` or `rad`;
frequency is explicitly `Hz`, `kHz`, `MHz`, or `GHz`. `phase_deg` may be blank
for a magnitude-only sample. A nonblank phase is useful for coherent work only
when `phase_reference`, the polarization basis, and the time convention are
also physically meaningful. `phase_wrap` is `-180_180` or `0_360` and declares
the interval used for `phase_deg`. The current versioned writer emits that
declaration on every row and normalizes exported phase into the declared
interval; the reader restores it to the dataset's units metadata. Older tables
without the column retain the signed `-180_180` default. This is representation
metadata only: phase values separated by 360 degrees describe the same complex
field.

The reader also deliberately supports two older unversioned layouts:

- GRIM tables with plain `azimuth,elevation,frequency` axes interpret
  `magnitude_linear` as linear power. Missing frequency units retain the old
  magnitude-based inference, but the loaded dataset history and metadata now
  flag that inference instead of silently presenting it as authoritative, and
  the loader also emits a Python `UserWarning` so headless and batch callers
  see it (for example, 450/900 values with no unit column load as GHz).
- CEM Tools tables with `azimuth_deg,elevation_deg,frequency_GHz` interpret
  their legacy `magnitude_linear` as field amplitude and square it. New CEM
  exports always write the versioned power column.

Versioned files reject the ambiguous `magnitude_linear` name. When a file
contains both linear and logarithmic magnitude columns, GRIM converts and
cross-checks them rather than arbitrarily trusting the first. Every frequency
must be greater than zero. A data row with fewer fields than the header is
rejected with its line number rather than loaded as a missing sample; a file
whose last row lacks a trailing newline is still read normally. Before creating
power and phase arrays, the loader evaluates the Cartesian axis product and
available RAM. It scans large tables twice instead of retaining a Python
dictionary for every row. `GRIM_MAX_CSV_GRID_GB` can declare an intentional
per-process limit after an unusually large grid has been reviewed.

## Plotting and dataset operations

Click a curve, scatter point, or legend entry to highlight that series and its
matching legend entry. Each frequency or polarization from the same dataset can
be selected individually. Use the legend to pick between overlapping curves, or
click empty plot space to clear the highlight. A PBP band is selected as a unit.
Delete removes the selected series' entire dataset or band from the plot.
Right-click a curve, point, or legend entry to change that dataset's
line width, line type, color, or switch between Line and Scatter. Scatter symbols
and symbol sizes are also adjustable. Styles apply immediately to the plot and
legend and remain in effect when replotting or using Hold during the session.
Each dataset has its own style, so lines and scatters can share a plot. Pan and
Zoom Box retain their mouse controls while enabled.

Switching the active dataset preserves available frequency, elevation,
azimuth, and polarization selections, including equivalent Hz/GHz and
degree/radian values. Selected spans adapt to the new dataset's spacing;
individual cuts match their actual values. If a cut is unavailable, GRIM
uses the available selection or defaults and reports the adjustment.

Ordinary azimuth, frequency, and elevation overlays draw each dataset at its
own sampled coordinates within the selected spans. Disconnected selections
remain separate selections; no interpolation or nearest-cut substitution is
performed. They are drawn as separate runs with a break between them, and a
selected sample with no neighbor is shown as a point marker. Point-by-point
bands and difference calculations still use aligned samples. Select several
polarizations to draw separate labeled curves in azimuth, frequency,
elevation, CDF, or Sector Stats plots. Frequency and elevation sweep legend
entries name the polarization, the fixed cut, the azimuth statistic (P50 by
default), and how many of the selected azimuth samples were finite, for
example n9/9. If curves kept with **Hold** combine different azimuths, the entries
name them, too, for example Az 90 to 130 deg. All data curves default to solid lines; use the line-type
controls to choose another style.
Sweep mean, median, and percentile reduce finite nonnegative linear powers,
including zero, before converting to the selected display unit. In Plot
Settings, **Interpolate between percentile samples** is unchecked by default,
selecting nearest-rank percentiles; check it to interpolate between powers.
The choice is saved in plot settings and recorded Python `sweep_options`.
It affects magnitude percentiles only;
phase percentiles select the phase of a nearest-rank power sample. Median
always averages the two middle powers for an even population.

Unweighted CDF legend medians also average the middle linear powers before
logarithmic conversion. For example, powers `[1, 100]` have a median of `50.5`,
or approximately `17.0329 dBsm`. Weighted CDF P50 keeps its empirical inverse-CDF
definition. A CDF pooling multiple frequencies in dBke ranks and averages the
frequency-normalized linear equivalents of its plotted levels; width in
meters has no single dBke conversion frequency for that population. Population
selection and weighting remain explicit: different selections or weights can
produce different scores even when the reduction domain is the same.

Native-cut measurements report mean and median in physical linear units
(m² for 3-D RCS, m for 2-D width), including valid zero returns. Displayed
standard deviation, peak-to-peak spread, crossings, and peak-drop widths retain
their displayed-unit meaning. Crossings and widths follow the curve as it is drawn,
so none lies between sectors selected apart or across missing samples. When a
plotted trace is in dB, **Mean** is the average linear power converted back to that
dB unit, and includes zero returns. A dBke frequency sweep averages the
frequency-normalized powers it plots.
**Mean of dB** is the plain average of the plotted levels; nulls pull it below
the average power. Other statistics of a trace, and the mean of a linear or
phase trace, describe its ordinate. Polarization-ratio medians average
linear power ratios before conversion to dB. RF Compare retains its combined
linear-power and dB-pattern agreement formula.

PBP draws a separate min–max band for each selected dataset and polarization,
bounding that dataset's selected cuts. To plot percentile datasets, first use
**Dataset Operations → Transform → Percentile** (or **Stats** for additional statistics),
then select those results and enable PBP. PBP does not calculate an additional
percentile. Bands follow the normal plot color sequence
(blue first) with transparent fills. With Hold enabled, each Plot adds new
bands in the next colors and preserves the existing bands. A band of the same
dataset, polarization and cuts replaces the one that is there, as with curves.
Turn off Hold or Clear to start again. Each band
has its own legend entry and can be removed independently. Heatmap fills
remain available for a single band in the PBP Fill Mode menu.

The **Percentile** dialog can reduce azimuth, frequency, or both. Check each
axis to reduce and use **Add band** to enter start/stop bounds. An empty band
table uses the entire axis. Azimuth bounds use degrees; frequency bounds use
the chosen Hz/kHz/MHz/GHz unit and are converted for each input dataset.
Both axes checked computes a joint percentile over all azimuth/frequency
samples inside each band combination, separately for every elevation and
polarization. Each combination creates a separate new dataset. Its coordinates
are the original samples inside the bounds, with the statistic repeated across
the reduced axes; exact requested bounds are also retained in metadata.
No boundary samples are invented. Explicit bands include both boundaries.
Azimuth bands follow the [azimuth rule](#azimuth-ranges-and-the-seam). Empty bands
are reported as skipped.

Right-click **Sector Stats**, or choose **Sector Stats → Box settings…**, to
define **Boxes**. Each row contains a box name, azimuth Start/Stop and frequency
Start/Stop. The two bands in that row stay paired: two boxes create two outputs
per selected input, rather than all combinations of two separate band lists.
**Add box** starts with the full available azimuth and frequency extents; edit
the four bounds to define the region you want. Box names must be unique.

The default uses **all available azimuths** inside each box. Check **Use the
selected azimuth range** to further restrict each box to the azimuth samples
selected in Plot Settings. Frequency bounds always use all acquired frequencies
inside that box, independently of the Plot Settings frequency selection.
Elevation and polarization selections still apply. Both boundaries are included,
boxes may overlap, and a stop azimuth below the start wraps through the seam
(for example, 170 to -170 degrees). Equal frequency bounds select one frequency.
Boxes with no acquired samples are reported as skipped. A direction stored twice,
such as 0 and 360 degrees, counts once. Large selections are prepared in the
background, and there is no cell limit.

Choose Mean, Median, Min, Max, or Percentile. Each box combines its azimuth and
frequency samples into one linear-power population per elevation/polarization.
**Interpolate between percentile samples** affects the percentile statistic and
copied percentile column; unchecked uses nearest rank. Apply/OK commits all
settings together; Cancel discards unapplied changes. Reopening retains the
applied boxes for the session, converting their stored degrees/Hz bounds into
the active display units. Wheel/trackpad scrolling does not change the dialog's
statistic dropdown or percentile value, even when those controls have focus.
The table and dialog remain scrollable.

**Load boxes…** and **Save boxes…** use CSV columns
`name,azimuth_start_deg,azimuth_stop_deg,frequency_start_hz,frequency_stop_hz`.
CSV files contain complete paired boxes in degrees and Hz. The former two-column
azimuth-sector CSV format is not a box definition; supply all four bounds.

Click **Create datasets**, or **Sector Stats → Create box datasets**, to create
one dataset per box and selected input. Each output keeps only original
coordinates inside its bounds, with the statistic repeated across its reduced
azimuth/frequency coordinates. Its name identifies the box and both bounds;
metadata retains the box name and exact physical bounds. The outputs store
linear power with undefined coherent phase and can be plotted or saved normally.
Dataset creation runs in the background and supports **Cancel Job**. Plotting,
Apply, and OK do not create duplicate dataset rows.

Legends and **Copy sector table** identify each box. For dBke, the plotted
aggregate is converted at the mean acquired frequency inside the box, explicitly
identified in the legend/table. Generated datasets retain their acquired
frequencies, so their dBke display uses each coordinate's frequency. Linear
plotting shows the unconverted aggregate. With Hold enabled, click Sector Stats
again to add the updated curves.

Bounded-statistics operations appear in the Python recorder. Single-output band
operations also work in **Record Actions**; recordings spanning multiple output
branches retain that recorder's existing single-chain limitation.

The current row is the active dataset: its parameter lists and axis units are
the display reference. Other selected datasets may use compatible Hz/kHz/MHz/
GHz or degree/radian storage; GRIM converts selections and labels without
changing their files. Every file loads with plain azimuth/elevation axes,
whatever its format; GRIM does not classify datasets as conic, great-circle,
or any other angular coordinate system and does not block overlays on that
basis. Make sure the datasets you plot together share a coordinate system.
Logarithmic plots can overlay dBsm, dBke, and dB data, including curves added
with **Hold**. Each curve keeps its native numeric levels; mixed plots label
the level axis **Mixed dB** and identify each curve's unit in the legend.
Removing curves updates these labels to reflect the remaining data. CDFs use
**Mixed dB** on their level (horizontal) axis, sector tables identify each
row's unit, and waterfall panels identify their native units. This display
does not convert between 2-D width and 3-D RCS. Linear overlays, RF Compare,
and Delta Map still require compatible physical quantities;
logarithmic comparisons also require the same dB convention.

Long curves and bands are display-reduced to a bounded number of points
(20,000 per curve, fewer when many curves share the canvas). The reduction
keeps the minimum and maximum of every bucket, both endpoints, and a break
wherever samples are missing, so a single-sample spike or null always remains
visible and no line is drawn across missing data, including on curves with
many scattered missing samples. Markers, hover, statistics and numerical
exports read the full-resolution samples. Large images instead show the
maximum of each block (peaks remain visible, narrow nulls may not); hover
reports the native cell value. On polar plots hover and marker azimuths use
the plotted angular unit and the tick-label convention (−180, 180], and two markers
differ by the shortest way around. Curves stand at the center where they are below
the smallest level of a polar plot, and markers there are hidden.

RF Compare uses one explicit selected azimuth, elevation, or
frequency sector per dataset and matches coordinates one-to-one. Its 0–100 RF
Agreement Index replaces Pearson correlation with agreement measures for strong
returns, the full pattern, normalized power error, and local-sector agreement.
The plot presents these as plain-language percentages rather than statistical
acronyms. The strong-return and full-pattern measures judge errors against the
pattern's own variation, or against 3 dB when the traces vary less than that.
Nearly constant responses such as spheres and calibration cylinders therefore
score by their level error. It also reports the typical first-minus-second level difference,
average level error, the smallest bound that holds for at least 95% of the points,
peak-coordinate shift, and the active statistics range. Statistics
use every common finite sample even when the displayed lines are decimated.
Phase comparisons are labeled as overall phase match, average phase alignment,
difference consistency, average phase difference, typical phase error, and the
weakest sub-sector, with wrap-safe calculations at the ±180° seam. The average phase
difference is not defined if the differences cancel, such as 0° and 180° in equal
numbers. Phase match and alignment are 100 for identical phase and zero for unrelated
or opposed phase. A constant phase offset lowers them as well: 60° gives 50 and 90°
gives 0. A phase
comparison with undeclared phase-center/time/basis metadata remains viewable
for legacy data, but the status message states the physical assumption.

For azimuth RF Compare, a compact row above the plot sets the Start and End
azimuth statistics bounds. The bounds initialize to the actual minimum and
maximum selected in the Azimuth parameter list. **Show all azimuths** defaults
off, so the plot initially shows only that sector. Turning it on displays the
complete common azimuth sweep for both datasets and the residual, but every
reported statistic remains restricted to the entered Start/End sector.
An end below the start wraps across the angular seam: 170° to −170° and
350° to 10° each select a 20° sector. The sector-only view uses a continuous
angle axis across the seam; Show all azimuths highlights both pieces. Statistics
follow the sector order and count a duplicated revolution endpoint once.
The yellow region marks that entered statistics range only when it is narrower
than the full common azimuth span; a full-span comparison has no highlight.

**Delta Map** beside RF Compare compares two selected datasets over any two
of frequency, azimuth, and elevation. Select the displayed ranges
and one polarization in the sidebar, then choose the horizontal/vertical axes
and the fixed third coordinate above the plot. The fixed-coordinate dropdown
contains the reference dataset's coordinates. Dataset A and B are named above
the plot; **Swap A / B** reverses the signed subtraction.

Each cell is the difference of the two logarithmic levels, labeled **A - B
(dB)**. Source values in the hover/click readout retain dBsm, dBke, or dB.
Blue is negative, red is positive, and the scale is symmetric around zero.
Turn off **Auto color limits** to lock a symmetric ±dB range across slices.
Clipped scales have colorbar extensions. **Cell values** labels maps up to
200 cells; larger maps retain the detailed hover readout. Click a cell to keep
its readout after leaving the axes. Export Plot and the Python recorder support
the map, including its axes, fixed slice, source order, and color limits.

Matching uses the existing physical coordinate tolerances (1 kHz and 1e-6
degrees), with no interpolation, fixed-axis broadcasting, or implicit angular
frame conversion. Mixed physical quantities or log conventions are rejected.
The selected reference grid is preserved: unmatched cells, nonfinite values,
and nonpositive powers are gray, never silently filled or floored. An absent
fixed coordinate, ambiguous match, or wholly unpaired slice stops the plot.
Only the selected 2-D slice is gathered, in the background when it is large. A
slice with more than two million cells, or more than 2,048 samples on one axis,
is drawn as blocks that each show their largest |A - B| with its sign. Hover
values, the paired-cell count and the automatic color limits use every native
cell. Delta Map always compares logarithmic levels; use RF Compare
for phase comparisons. Each colored box represents a sampled coordinate pair,
not an average over its drawn area.

Waterfall cut controls have dedicated down/up buttons beside each named
parameter. Each click moves to the previous/next measured coordinate, including
on irregular grids; holding a button repeats. Buttons disable at the first and
last sample. Click a waterfall panel to choose the sample sequence for stepping;
other panels independently snap their linked cuts to that physical position.
Typed coordinates and keyboard up/down arrows remain available. Stepping uses
full-precision native coordinates, independently of rounded display text.

**Slider** in **Plot Manipulation** is available for both Plots and ISAR.
For **Az. vs D.R.**, **ISAR**, and **Composite**, Frequency moves a band whose **Bandwidth**
is entered in the dataset's frequency units. Azimuth moves an **Aperture width**
in degrees; Elevation steps individual acquired elevations. Other plots retain
single-coordinate stepping. The sweep covers the entire available parameter
list, replaces that axis's selection, and retains the other axis selections.
Coordinates without data for the selected polarization are not in that list,
so the slider and sweep export skip them.
The slider is the single playback system for range images. Its window advance
selector applies equally to azimuth and frequency:

- **Adjacent windows (advance = width)** is the default: width 15° produces
  0–15°, 15–30°, 30–45° on a dataset starting at 0°.
- **Custom window advance** specifies the distance between starts in degrees
  or the dataset's frequency units. Width 15° and advance 7.5° gives overlapping
  windows; an advance larger than the width leaves gaps.
- **Advance one acquired sample** uses each acquired coordinate as a start,
  followed by a final full-width window ending at the upper bound.

Adjacent and custom windows start at the dataset's lowest coordinate and clip
at its highest coordinate; final windows may be shorter. Endpoints are inclusive.
Duplicate sample sets and windows with fewer than two acquired samples are
omitted. The sequence preview shows the first windows, final window, and count.
Arrows, dragging, playback, and export all use this same plan. Windows do not
wrap across the end of the dataset. The numeric Plot Settings aperture remains
available for a single circular window across 0°/360°.

The slider replaces its axis selection and disables the corresponding Plot
Settings band/aperture filter. Other axis selections remain unchanged. It does
not interpolate missing measurements. A narrower frequency band gives coarser
range resolution.
Sequence plans are cached until the dataset axes or sweep settings change;
position labels are formatted only when needed. Box statistics disable frequency
playback/export because each box owns its frequency band; use Elevation for that
plot's playback.

ISAR and Composite slider/export frames retain lightweight display results and
their formation recipes. Opening Mask Cut stops playback and rebuilds the selected
frame's cut source in the background: its measured samples and, for ISAR, its
complex pixels. This preserves cut accuracy without retaining those extra arrays for
every playback frame. If the underlying source changed, replot before cutting.

**Seconds / frame** sets GUI playback pacing. Playback waits for each completed
plot, then waits the chosen interval before advancing; expensive reconstruction
can therefore make GUI playback slower. **Export sweep…** offers a numbered PNG
image sequence, MP4 video, or animated GIF, a separate **Seconds per frame**, and an **Export every Nth position** control to skip positions (including the final one). Video timing is
independent of computation speed. Export uses the current plotting settings and
requires Hold to be off. Set fixed axis/color limits in Plot Settings if needed
for comparisons across frames.

Each export creates a new folder under the chosen destination, containing
captioned frames and `manifest.json` with the values, sample rows, and timing.
PNG files themselves have no playback duration; their manifest records it.
GIFs loop continuously and use a 256-color palette per frame. GIF timing is rounded
to hundredths of a second, with a maximum of 655.35 seconds per frame.
MP4 and GIF export also retain their PNG frames and encoder log. They use a system FFmpeg
or the `imageio-ffmpeg` package included in the setup requirements. Progress is
cancelable; completed frames remain available after cancellation or failure,
and the manifest records that the sweep is incomplete. Original selections and
filters are restored and the original plot is recomputed when export ends.

Rendering caps the number of visible lines, points, image cells, waterfall
panels, and explicit ticks. Line and magnitude-image reduction retain bucket
extrema; oversized phase images stop with a request to narrow the axes rather
than applying a nonphysical scalar phase reduction. These display limits do not
change stored samples or reported full-resolution statistics. Overlap,
statistics, interpolation, medianization, Range Cal, native `.grim` saves,
dataset loading, and CSV export run in the dataset worker so large jobs do not
freeze the GUI. High-memory dataset work and ISAR reconstruction are serialized
to protect process memory; files dropped during ISAR are queued and load when
the reconstruction reaches an idle boundary. Interpolation and medianization
accept physical degrees while retaining each dataset's native angle unit and
preflight output axes/RAM before allocation. Statistics operates on linear
power—not on already-logarithmic dB samples—and repeats each result along the
selected reduced axes on the original grid by default. Unreduced coordinates
retain their own results. For example, reducing only azimuth gives a constant
azimuth curve separately for each frequency, elevation and polarization. The
output is checked against the available memory budget before allocation. In
**Stats**, uncheck **Repeat each statistic across the reduced axes on the original
grid** to request a compact dataset with one coordinate per reduced axis instead.

The standalone **Percentile** button is an azimuth-reduction preset of the same
statistics workflow. It asks for the percentile (90 by default), computes
it across all azimuths on linear power, and repeats that value at every original
azimuth. Each frequency, elevation and polarization combination has its own
percentile. All original coordinate arrays are preserved. Coherent phase is
undefined, and the original datasets are unchanged. Statistics across azimuth
count a direction stored twice, such as 0 and 360 degrees, once, and use both
samples for the maximum and minimum.

Both **Percentile** and **Stats** offer **Interpolate between percentile samples**.
It is unchecked by default, using the nearest-rank percentile: select the
observed value at rank
`ceil(percentile / 100 × N)` among the `N` non-missing samples, with rank 1 as the
minimum. For example, P90 of powers `[1, 2, 3, 100]` is `70.9` with interpolation
and `100` without it. Check the option to enable linear interpolation. The
choice applies only to percentile statistics and is
saved in result metadata and recorded Python operations. Scripts can use
`dataset.statistics_dataset("p90", axes=("azimuth",))` for the default nearest
rank, or pass `interpolate=True` to enable interpolation. Explicit saved choices
are retained; settings without an interpolation choice default to off.

The divider between Datasets and Parameters can be dragged vertically: dragging
it upward enlarges the parameter lists and reduces the dataset table, while
dragging it downward does the reverse. The active row continues to drive the
parameter lists. `Ctrl+O` opens datasets, `Ctrl+Shift+O` performs Overlap, and
ordered subtraction/division use selection order. Delta-dB and coherent
division require exactly two operands. **Join / Merge…** (also `Ctrl+J`) opens
one dialog for unioning existing bins without interpolation. The default merges
equal or complementary finite overlaps and rejects conflicts; priority and
averaging policies must be selected explicitly.

## ISAR formation and numerical results

The ISAR tab uses a static-scene, far-field, monostatic model to form an image
from complex phase history. The user chooses which data to plot. SENTRi theta,
other elevation conventions, near-field/bistatic geometry, motion, phase
references, and range-phase declarations do not block formation. The selected
numeric azimuth/elevation values are used as supplied after degree/radian unit
conversion; SENTRi elevations are not automatically relabeled. Use **Dataset
Operations → SENTRi El→GRIM** when you want that coordinate conversion.

Metadata that disagrees with the imaging model produces informational notes,
not confirmation dialogs. Missing conventions remain recorded assumptions.
The status/tooltip, numerical results (`isar_metadata_notes`), and saved ISAR
artifact retain these notes. Formation still uses the same model; it does not
add bistatic, near-field, or motion-compensation processing based on a tag.
Frequency units must be declared as Hz, kHz, MHz, or GHz. Missing complex phase,
insufficient samples, invalid axes, degenerate geometry (including signed
elevation ±90°), unsupported algorithm parameters, and memory limits still
receive numerical validation.

ISAR and Az. vs D.R. conjugate unambiguously declared `exp(-jwt)` samples before
processing. The source remains unchanged and the result records normalization.
Conflicting or malformed time declarations leave samples unconjugated and add
an informational note; strict metadata checks remain in dataset-changing
operations. Positive two-way range phase `S~exp(+j*2*k*R)` no longer requires
Flip X/Flip Y or conversion before plotting. A note describes the possible
mirroring, and the selected flips are honored. Range–Freq also treats ambiguous
phase declarations as notes, retaining its existing normalization of usable
range-phase declarations.

ISAR and Composite place scatterers in the body axes a dataset declares: +X
toward azimuth 0° and +Y toward azimuth 90°, the axes that **Phase Center** uses.
This applies to GHOST 2-D and BoR fields, Assembly and other vehicle-frame 3-D
responses, SENTRi files, and any dataset moved with Phase Center. **Range Cal**
keeps the axes that the DUT declares; swapping elevation and azimuth ends the
declaration, and swapping back restores it. **Phase Center** follows the range
law that a dataset declares, or its time convention if it declares none, so a
mirrored law moves the same way in the body. Composite and
wide-aperture axes are then labeled **Body X → azimuth 0°** and **Body Y →
azimuth 90°**; narrower sectors keep cross-range and range labels at their
acquired azimuth. The x and y axes of a mesh in Assembly are these body
axes when the mesh's +y is at azimuth 90°, as in a file that was solved from that
mesh. With +y at azimuth N, rotate a CAD overlay by N − 90° to match. Datasets
without such a declaration keep the cross-range/down-range frame at azimuth 0°,
which assumes the opposite azimuth direction; use Flip X or Flip Y if a known
scatterer appears mirrored. A mask saved on an image with a different body frame
is not loaded.

Flip X applies only to ISAR cross-range and is disabled on Az. vs D.R., whose
horizontal coordinates remain acquired azimuths. Flip Y mirrors the range
coordinates and image together. For a horizontal scene, ISAR reports horizontal
range at nonzero elevation; Az. vs D.R. reports line-of-sight range. Both retain
the dataset's phase-reference origin.

Down-range on Az. vs D.R. is positive away from the radar, as in the Time Gate: a
scatterer nearer to the radar than the phase-reference origin has a negative
range. This includes GHOST 2-D files, which earlier versions drew the other way
around. If you turned on Flip Y to correct them, turn it off.

**Reconstruction** offers these methods, for ISAR and for each look of Composite:

- **Recommended**, the default, is backprojection. If **Interp Az** places an ISAR
  sector below 90 degrees on an azimuth grid, it is Accurate PFA instead.
- **Coherent backprojection** sums the measured samples at their own angles and
  frequencies. A target anywhere in the shown area has its level to about 0.2 dB in a
  sector of up to 180 degrees. In a wider one, or with the Rectangular window, a target
  between two pixels can read up to 0.6 dB low. A 401 by 401 sweep takes about
  half a second.
- **Accurate PFA** resamples to a Cartesian grid first. Near the edge of the image
  it can read several dB low, mostly if a sweep has fewer than 80 angles or
  frequencies. It keeps only the cross-range detail that the lowest frequency
  has, so in a very wide band its image is blurrier in cross-range.
- **Fast PFA** aligns only the cross-range axis and leaves out range curvature. It
  is the quickest, but it smears targets away from the center in range and reads
  them low, sooner in a wider sector. The status line states the range beyond
  which that costs more than 1 dB, if it lies inside the image.

Coherent apertures of 90 degrees or more always use backprojection, which
supports a full 360-degree sweep. The 90-degree boundary
is a restriction of the current sector PFA implementation, not a physical
coherence limit or a loss of sine monotonicity at a 90-degree total aperture.
Composite remains a separate nonlinear maximum-magnitude combination of narrow
looks; it is not a coherent full-aperture reconstruction.

The plot shows only the area that the samples support. Every look supports up to
`c/(4 f da)` across its line of sight at the highest frequency `f`, with the
azimuth step `da` in radians, and up to `c/(4 df)` along it. A place is supported
if that holds for all looks of the sector. In a narrow sector the area is nearly a
rectangle; in a wide one its corners are missing and stay blank. For **ISAR**, the
status line states the largest cross-range and range of the area. A point outside
it reads too low and appears again elsewhere.

If parts of a sweep have different steps, each look counts with the steps around it, so
the coarsest part limits the area most. Such a part is three or more equal coarse steps
in a row, or eight uneven ones that are larger on average. In a **Composite**, every
look adds the area that it supports itself. A missing sector or band is a gap
instead and leaves the area as it is, and so do single missing looks, uneven steps,
and an even sweep whose azimuths or frequencies were rounded. If rounding explains
the uneven steps of a sweep, ISAR, Composite, and Az. vs D.R. use the even steps, and the
status line says so with the unit of the rounding. The whole sweep in the file decides
that, not only the selected part. An exact sweep that lacks every tenth sample, for
example, stays as it is.
In a joined file, each look counts with the frequencies that it has, also if some of
its samples are missing. Two or three
passes with a small azimuth offset form one image together, with the area of one pass.
Az. vs D.R. shows each azimuth up to `c/(4 df)` in the same way. If its frequency steps
differ, it also sums the samples at their own frequencies, each with the share of the
band that its steps cover. If the frequencies scatter around even ones by up to about
0.4 of a step, it first computes what an even sweep would have measured, which can raise
the noise by up to 3 dB. That works for looks without missing samples and up to 2,001
frequencies. Other scattered looks also show each target weakly at all ranges, 12 to
40 dB below it: the more scatter, the stronger.

For apertures of 90 degrees or more the plot is a square that every look supports. To
image another area, enter the
cross-range and range half extents in meters in **Plot Settings → Advanced**; that
scene is shown whole, in a Composite as far as its looks support it. Each image's plan,
made from the acquired samples, is recorded with the result. Passing a sampling check is not a guarantee of interpolation
accuracy; upsampling cannot recover missing measurements.
**Fit Both** returns to the supported area. Panels whose samples have
different steps each open at their own limits, and the status line states them in
panel order. The axis limit boxes then hold the widest range; any other value
entered there, and zooming in one panel, applies to all of them. Coherent bounds use the mean-look frame; composite bounds use the
fixed body frame. Elevation projects the horizontal image plane and cannot
independently resolve height from one angular cut.

**ISAR** forms one coherent image per selected contiguous sector; **Composite**
forms a qualitative max-look composite. The scripting API also retains its
legacy `aperture_mode="auto"` policy (composite above 20 degrees); request
`aperture_mode="coherent"` for full-circle coherent formation, or explicitly
select `reconstruction="backprojection"`. Every composite sublook
respects a 10-degree angular bound, including acquisitions whose angular density
changes. Consecutive looks overlap by at least 75%, or as far as the azimuth
spacing allows: the taper fades each look to zero at its ends, so a broadside
flash between two looks that only touched would almost disappear. With Hanning,
a flash at least 3 degrees wide reads within about 1 dB wherever it falls, away
from the ends of the selected sector. A full-circle selection has no ends; its
looks continue through 0/360. Azimuths stored without phase in the chosen band
are left out before the looks are formed, with a note; the looks beside such a
gap end at it. An azimuth with less than half the samples of the fullest one
counts as empty, for example where one of two joined bands has a gap. A stretch
between two gaps is left out when it spans less than 5 degrees and less than half
of the longest stretch: its coarse image would cover the others. Regular strided angular selections form a band;
disconnected physical sectors form separate images. Sectors that meet at 0/360
or ±180 degrees are one aperture and form one image. An isolated sector produces
an actionable error.
Composite grid size is configurable from 32 to 4096 pixels per side. Scene bounds
crop the retained result but do not reduce the full coherent FFT or add resolution.
Frequency-band controls display the dataset's own units and acquired bounds.

For a full-azimuth coherent image, select the complete measured azimuth sweep
and click **ISAR**. Leave the aperture window off, or set its width to 360 degrees.
To inspect a narrower look, set the aperture center and width (including a window
crossing 0/360 degrees) and apply the settings. This reforms the image from those
measurements; zooming or spatial cropping does not change the angular aperture.

Backprojection uses the native measured angles and frequencies, skips nonfinite
samples, and counts a duplicated closing revolution endpoint once. It preserves
complex phase and normalizes by the actual weighted coherent gain. The sum over
all samples is calculated with a nonuniform FFT, which agrees with the direct sum
to about three parts in ten million of the peak. Uneven frequency or angle spacing
takes no longer than even spacing.
The optional azimuth interpolation grid (**Interp Az**) is not used by backprojection. At a
full circle the angular weights are uniform, avoiding an arbitrary seam taper;
the chosen frequency window still applies. Sectors use both selected windows.

If parts of a sweep have finer steps, backprojection gives every sample the weight of
the part of the sweep that it stands for, half the way to its neighbors on both sides.
Otherwise the finer part would count more and leave a false return beside a strong
target. In a joined file each look goes by the frequencies that it has. A gap or a
missing look counts as the smaller step beside it, so an even sweep has equal weights
also with gaps, and the taper goes by the part that was measured. Unequal weights
raise the noise a little, typically by about 1 dB. The part with the coarse steps now
has its full share, so what it alone would show away from a target can stand out a
little more.

Full-circle images use the fixed 0-degree body frame unless an aperture center
is explicitly supplied. Other sectors use their mean-look frame. Advanced scene
half extents define the backprojection output grid; without them it covers the
supported area described above. Pixels are a quarter of the resolution. A memory
preflight and cancellation apply.
Reported resolution is based on projected spatial-frequency spans; native-support
origin PSF cuts report sampled FWHM when resolved, without a claim to 2D sidelobe
metrics or alias-free imagery. Real scattering can change with aspect and can
interfere under full-aperture coherent summation.

Backprojection retains complex images for scientific export and recipe replay.

Headless formation (`form_isar` in the scripting API) reports physical ranges,
sampling/curvature warnings, coverage/gaps, nominal resolution, and windowed
origin PSF cuts for each image. Power FWHM, peak sidelobe
ratio and integrated sidelobe ratio describe **one-dimensional
cuts** through the origin response on the actual gridded support, not a full 2D
ISLR or an off-center focusing guarantee. Composite formation is
nonlinear and has no single fixed PSF; composite artifacts retain individual
look diagnostics.
Worker-stage progress appears in the status bar. Changing an ISAR setting or
applying new ones stops a running formation at its next processing block.
The taper window applies to both Fourier reconstruction methods.

Nonuniform samples are interpolated only within acquired support. Missing
frequency or azimuth sectors are placed on the uniform working grid with zero
measurement weight; GRIM reports their count, size, unsupported fraction, and
resulting phase coverage. It never turns a large unmeasured sector into
fully-observed synthetic samples. An excessive expansion stops with guidance to
form contiguous bands separately.
Fast and Accurate PFA share interpolation geometry between the complex numerator
and coverage. Fully observed stencils use windowed-sinc interpolation, or a local
polynomial on nonuniform axes; stencils
touching missing data use the same positive linear weights for both arrays.
This preserves the coherent gain of an origin point under missing support.

`save_isar_artifact` in the scripting API saves a formed result as a
transactional `.isar.npz` artifact. Coherent looks include the complex image and
distance axes, with magnitude derived losslessly on load instead of stored as a
redundant second image. Magnitude-only wide composites retain their magnitude
array. Storage adaptively skips slow ZIP compression for noise-like complex data
and uses it when a bounded sample predicts useful savings, including for flipped
or strided images. Every artifact includes a versioned JSON manifest with
selected-source content digests, source history/conventions, formation settings,
user-assumed undeclared convention fields, coverage, and sampling
diagnostics. Save and load
preflight array headers, normalized working bytes, band/cell counts, and
recursively bounded metadata before numerical extraction; complex axes,
post-cast overflow, malformed legacy magnitude, object payloads, duplicate/path
members, and oversized manifests fail closed. Wide max-look composites
explicitly record that no complex image exists.

Artifacts also save all six gap diagnostics with units, engine version,
realized spatial-frequency support, phase/frame conventions, accuracy plans,
PSF metrics, memory accounting, and exact composite sublook indices.
Complex pixels use a spatial-frequency-origin-demodulated phase convention;
`physical_coefficients(image, x_range, y_range, image_contract)` restores physical
point-coefficient phases. It does not make a general FFT image an exact sparse
point model. Image intensity remains generic dB, not calibrated per-pixel dBsm
or dBke. Pixel-center axes are displayed using their outer half-cell boundaries.

Scripts can reload an artifact without its original acquisition using
`load_isar_artifact`, and compare two with `compare_images` (after
`hydrate_band`), all from `GRIM_Backend.scripting.api`. Comparison refuses
mismatched image frames, normalization, acquisition, or declared
phase/calibration conventions, reports
A-minus-B image intensity in dB, and resamples only **linear intensity** onto
the physical overlap when explicitly allowed. A polarization basis declared by
only one of the images is an assumption, which the result's `notes` state. Bases
that differ only in the direction of V are compared, because the sign of VH/HV
does not change the image intensity.

The scripting API also keeps the ISAR recipe functions (`recipe_from_params`,
`save_recipe`, `load_recipe`, `recipe_arguments`). A non-executable
`.isar.json` recipe stores physical azimuth, frequency, elevation and
polarization selectors; replay validates them against the target dataset, and
equivalent Hz/GHz axes match:

```python
from GRIM_Backend.scripting.api import load_recipe, recipe_arguments, form_isar

options = recipe_arguments(dataset, load_recipe("image.isar.json"))
bands, elapsed = form_isar(dataset, retain_complex=True, **options)
```

`plan_isar(unwrapped_azimuth_degrees, frequency_hz, ...)` and the bounded native
`PolarPointOperator` forward/adjoint are available through the scripting API.
The adjoint maps measured samples back into the image domain. It does not invert the forward operator.

Export Plot is refused while a newer formation is pending or after the canvas is
cleared, so a previous canvas cannot be mistaken for current settings.
Plotting-tab renders use an independent freshness counter and cannot
invalidate a still-current ISAR image. The Python recorder captures the exact
accepted worker-start recipe and current display style for headless replay,
rather than rereading controls that changed while the worker ran. Headless ISAR
uses the GUI's peak-preserving display bound, -120 dB intensity floor, physical
unit/frame labels, color scale, and aspect settings. Long selector and
interpolation axes are emitted as compact hard-coded
`numpy.linspace(start, stop, count)` expressions only when that expression
reproduces every float64 value exactly.

The reusable ISAR preprocessing cache is byte-bounded and synchronized so
independent headless image formations may run concurrently.
Small interpolation geometry plans share an additional 8 MiB LRU cache; blocks
adapt to long axes. Selected-source hashes use bounded blocks while preserving
the exact previous digest, including in-place mutation detection. Memory
diagnostics separate source power/phase arrays, retained earlier band results,
caches, and the additional formation allowance. This is not a total process-RSS
cap; the application, raw source arrays and plotting also consume memory.

### Crop / Slice and Regrid

<a id="azimuth-ranges-and-the-seam"></a>
**Azimuth ranges and the seam.** Crop, statistics, Sector Stats, RF Compare, CDF
sectors, means in Measure and Waterfall, PPT statistics, ISAR and Composite share one
rule. A range runs from start up to stop, so 350 to 10, or -10 to 10 on a 0–359
axis, passes through the seam. A difference between two angles is the shortest way
around. A direction stored twice, such as 0 and 360
degrees, counts once: its first sample is used, and the repeat only fills cells
that the first one is missing. Maximum and minimum use both samples, and GRIM
says when the two differ by more than 0.1 dB. This holds for a sector as well:
0 to 10 also uses a look stored at 360. An axis longer than one turn passes
directions again, and there every look counts. Stored coordinates and their order
never change.

A plot of several datasets matches directions too: beside an active dataset from
0 to 355, a look that another file stores at -10 appears at 350. The axis keeps
the numbers of the active dataset. A direction, frequency or elevation that the
other file does not have stays out. An axis longer than one turn is matched by its
stored numbers.

Crop follows the same rule: 90 to −90 keeps the rear half of a −180 to 180 sweep,
and −90 to 90 keeps the front. The status line, the history, and the result of a
recorded action show the sector and the number of looks, and `crop_dataset` warns
when the bounds decrease. Increasing bounds cut out one stretch: 0 to 10 leaves
out a look stored at 360, and on an axis longer than one turn they select stored
coordinates.

**Crop / Slice** creates an exact subset without interpolation. It can use the
values selected in the parameter lists or inclusive numeric ranges, optionally
retaining every Nth azimuth, elevation, or frequency sample after the range is
applied. A stride is source-sample selection: it performs no averaging,
low-pass filtering, or anti-aliasing. Polarization can also be sliced. The GUI
shows angular ranges in degrees and frequency in the active dataset's display
unit, then converts the request for each selected dataset.

**Regrid** linearly interpolates one of azimuth, elevation, or frequency onto a
strictly increasing target grid. The GUI's start/stop/step form resolves the
largest grid point that does not exceed stop. Every target coordinate must be
inside the source extent; GRIM does not extrapolate. Cells with usable phase
are interpolated as a complex field, while magnitude-only cells use linear
power interpolation and keep phase unknown. Regridding to a coarser spacing is
not an anti-alias filter. The GUI reports that fact in status and performs the
requested regrid without a second prompt.

Linear complex interpolation is exact at source samples, but between two
samples whose phase differs by `dphi` the magnitude drops by up to
`20*log10(cos(dphi/2))` dB: about 0.5 dB at 38 degrees, 1 dB at 54 degrees and
3 dB at 90 degrees of phase change per step. For a scatterer at distance `R`
from the phase center, `dphi` is about `4*pi*R*df/c` per frequency step and
`4*pi*f*R*dtheta/c` per angle step (radians). Regrid and Align measure the
largest source phase step, record it with the predicted loss in provenance
(`regrid_support_json` / `align_sampling_json`), and warn above 0.67 rad.
Finer source sampling, or translating the phase center to the target first,
reduces the loss.

### Join / Merge

**Join / Merge…** forms the union of all four axes using existing coordinates,
without interpolation. Its default **Join: reject conflicting overlaps** is
the choice for complementary shards: any conflicting finite overlap stops the
operation. The same dialog offers four explicit conflict-resolution policies.
Input order is significant for the priority policies:

- `priority-first` keeps the first finite power/phase sample as one atomic
  sample; later inputs still fill missing cells.
- `priority-last` keeps the last finite power/phase sample as one atomic sample.
- `power-mean` averages repeated finite samples in linear power. Phase remains
  available in single-source cells and becomes unknown in cells with multiple
  contributors.
- `coherent-mean` averages usable complex fields. Samples with finite power but
  missing phase are masked individually and counted. Files that declare opposite
  time conventions or range-phase signs are refused, as by **Coherent +**. Other
  missing or conflicting phase-reference and time-convention annotations are
  recorded as advisories without changing the supplied samples.

Azimuths one turn apart, such as 350 and -10 degrees, are one direction. A file
from 0 to 355 and one from -180 to 175 give one circle, in which each direction
is stored once. The default join does so where the samples agree; where they
differ, it keeps both files' azimuths side by side and says so. The four policies
always merge them into one sample, also a second turn that is stored in a file of
its own. When the result goes once around and has both ends, such as 0 and 360,
both are merged from the same files. A file that is longer than one turn on its
own keeps its azimuths, and so do the files that are merged with it.

Files can store V in opposite directions: GHOST, SENTRi and Assembly toward
decreasing elevation (`earth V/H`), **Wedge → Conic** toward increasing elevation
(`grim_conic_spherical_vh_v1`). VV and HH are the same in both, VH and HV have
opposite signs. Join, Merge, **Coherent +**, **−** and **÷**
therefore bring all inputs to the basis of the first one that declares it, as
Assembly does. **Range Cal** brings both references to the basis of the DUT, and
**Wedge → Conic** a file that already declares the opposite direction to its own.
The status line names the files whose VH/HV sign was changed, and the result's
history records it. The direction cancels out in a ratio of two fields, so its VH
and HV are never changed. A file without a declared basis, such as an imported CST
or Xpatch file, is never changed either: beside a conic file the status line asks
you to check the sign of its VH/HV. This also applies to SENTRi data saved as
`.grim` before GRIM recorded the basis; import the SENTRi table again to correct it.

A field that **Phase Center** moved adds up with an unmoved one at another phase.
**Coherent +**, **−** and **÷**, Join and Merge therefore name in
the status line which files were moved, by how much, and which were not. So does
**Range Cal** when the DUT and the measured calibration differ. The samples stay as
they are, because a move can also bring two files to one origin. Files that were
moved alike, powers, and a merge that takes the phase from only one of them need no
such check. The result's history records it, and a script gets the same words as a
warning.

Files also store their channels in different orders, such as VV, HH, VH, HV and
VV, HV, VH, HH. **Coherent +**, **−** and **÷**, **Incoherent +**
and **−** and **Δ dB** match them by name, and the result has the order of the first
file. A channel that only some of the files have is left out and named in the
status line.

The native-axis tolerance defaults to `1e-6`; selected datasets must use the
same storage units. The chosen tolerance is retained in history and recorded
Python commands for strict joins as well as merges. For merge policies, the GUI
reports overlap, missing, contributor, and resolved-conflict counts; the result's
`grim.stitch-provenance.v1` record retains policy, tolerance, counts, metadata
assumptions and input sources. All policies create a new unsaved dataset.

### Extrusion estimates

**Extrusion…** replaces the separate dBke/dBsm conversion buttons. Choose
**3D RCS → 2D width (dBsm → dBke)** or the reverse, and enter extrusion length
in inches, feet or meters. The initial direction follows the first selected
dataset's quantity and can be changed. Incompatible source quantities are
reported as skipped. The calculation and Python recording use length in meters.

The existing model assumes broadside illumination of a uniform extruded body:
`sigma_3D = sigma_2D * 2 * L² / wavelength`. This is an extrusion estimate, not a
general conversion of arbitrary 2D/3D geometries. The dialog shows the formula
for the selected direction. Output history records direction, length and the
geometry assumption; dimensionless power ratios are rejected.

### Phase and azimuth wrapping

**Wrap** can place phase values, azimuth coordinates, or both into `0_360` or
`-180_180`. Phase wrapping is a modulo-360 representation change only: stored
linear power, missing-phase cells, and the physical complex field are
unchanged. The resulting dataset records the choice as `units["phase_wrap"]`;
native `.grim` and versioned flat CSV preserve it. Azimuth wrapping is a
coordinate operation instead: it reorders the grid and merges samples that
collapse onto the same wrapped coordinate, such as the 0° and 360° endpoints of
a closed sweep. Missing cells are filled from the alias. Where both hold finite
values that differ, the sample that comes first on the source azimuth axis (the
opening sample of the sweep) is kept and the later repeat is discarded; the
status bar and dataset history report how many seam coordinates were resolved
that way. **Medianize** treats a closed sweep the same way: the seam direction
is counted once, using the opening sample where the closing repeat differs.
Scripts that need the strict behavior can pass `seam_conflict="error"` to
`wrap_azimuth()` or `medianize_azimuth()`.

## Assembly

Assembly holds the vehicle as one list of parts: the body, 3-D parts such as an
inlet or latches, and line expansions. **+ Add part** adds one, clicking a
part shows its settings, a message names the next thing to fill in, and **Build
vehicle** checks everything and saves the result. The
[vehicle assembly guide](ASSEMBLY_WORKFLOW.md) describes each step; this section
covers the file formats, checks and limits. To add complete responses together, use
**Coherent +** or **Incoherent +** in the **Plotting** tab. The 3-D view remains
visible beside the list and uses the axes of the vehicle's CAD model, with `+z` up.

Points come from a CSV, in the units at the top of the tab, with one row per point. A line
expansion has the columns `line, x, y, z` and a 2-D response. A 3-D part has a response that stays
where it was solved, or a copy of it at each point of a CSV with the columns `x, y, z, angle`.

For the build GRIM writes the points and the lines of all parts to two files of its own, with
the directions that it took from the surface. GHOST's local and unattended/HPC feature workflow
reads them too. The header is followed directly by data rows, without a units or comment row:

```csv
placement_id,dataset_id,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z
```

```csv
line_id,dataset_id,segment_index,x1,y1,z1,x2,y2,z2,n1x,n1y,n1z,n2x,n2y,n2z
```

The 3-D view shows the locations with the selected
surface mesh or embedded BoR profile before an output path or response mapping
is required. It is visual QA only.
Unchecking **Use** on a part, or on a single placement under **Checks and options →
Advanced → Single points and lines**, omits it from the view, physical validation, response
loading, and build; a left-out part does not need a response file.
When the CSV of a part is read again, a copy or line that was left out stays left out if it is
still at its place.
Use **Find** there to filter by instance ID, dataset ID, or mapped response;
filtering never changes membership.
A build, or **File → Save**, saves the body, 3-D parts, CSVs, response
mappings, tolerances, study samples and exact membership in one `.assembly.json` file,
with the points and lines beside it. Paths are stored relative to that file
when possible. Opening a vehicle warns when an input is missing or has changed;
it never silently treats changed bytes as the saved configuration. Opening
another vehicle or closing GRIM with changes that are not saved presents **Save / Discard /
Cancel**; a vehicle that never had a file is kept under **File → Recent**. Only files of the
current version (13) open. The folders of the parts list are saved with the vehicle and never change
its plan or result. **File → Save copy with files…** writes the vehicle and a copy of every file that it
uses into a new folder, sorted as in the parts list.
If every part is left out, the view deliberately shows the
clean body alone. Validation and build also accept this body-only baseline,
including a body with no placement CSVs. A body-only build needs no mounting
mesh and publishes a zero feature-only sibling.
The selected clean-body `.grim` is preflighted before it receives a ready check.
An embedded BoR response may supply its own preview geometry; an external 3-D
body with enabled features requires its matching surface mesh. A malformed ZIP or incomplete GRIM
key set is shown as unready rather than being counted as a body.
**Advanced → Check placements** then checks the body skin, supplied normals, and mapping
completeness. Placements that no angle sees are listed at once, and **Every placement
check** under **Advanced** has a row for each enabled point and line. A click on a row
marks the placement in the view.
What can change the result is listed in full and counted in the bar at the bottom;
routine notes are kept apart under **Advanced → Notes for the record**. Mesh QA also
reports open edges, nonmanifold edges, duplicate facets, and inconsistent
winding; these are warnings because an intentionally open skin can still be a
valid placement surface, but they deserve review before enabling shadowing.
**Build vehicle** is locked until every required input is ready. It runs the same
placement check first unless the exact current configuration has already passed,
then goes on to the result. Only a very large workload has to be accepted first. The
action performs the full response evaluation and writes the result. Its progress bar covers the
direction/frequency work, and **Cancel** cooperatively stops before publication. A canceled or failed build
keeps any existing output and removes its temporary artifact. An unchanged
validated plan is reused at assembly time; any
path, option, or source-file change invalidates it. Prepared base, surface,
placement CSV, and active response bytes are hash-checked again before the
atomic output is published. Existing output replacement
requires confirmation, and output aliases of the clean body or mapped responses
are rejected. Before loading the large response cubes, Assembly estimates peak
RAM and the scratch space needed for its two atomic staging archives. An
oversized job fails early with the requested grid, estimated requirement, and
remedies; a confirmed per-process allocation can be declared with
`GHOST_MAX_SOLVE_GB`. The preview draws locations and
paths, with magenta arrows for supplied outward point/line-endpoint normals.
Lavender point arrows show the roll reference projected perpendicular to the
normal—the solver-effective local `+x`/azimuth-zero direction. Arrow lengths
are normalized and scaled from the non-vector scene extent for display only;
they do not encode vector magnitude or alter validation. The view omits
zero or parallel arrows instead of treating the preview as a validation pass;
**Check placements** reports those errors precisely.
For line paths, the preview can additionally draw signed frame arrows: `+t`
follows the CSV head-to-tail order and `+b = +t × +n` identifies the coupon's
signed across-gap axis. Reversing line order is therefore a physical change for
an asymmetric response, not merely a display change.

The viewer's **Display** menu sets the camera, the units of the axes (inches,
feet, millimeters or meters), and how the body is drawn: **Solid**,
**Solid + edges** or **Wireframe**. **Arrows** adds the ones described above.
A body of more than 30,000 facets is drawn with that many, and a wireframe with
4,000 while it is dragged.

The eyes in the parts list hide parts in the 3-D view only. They do not include or
exclude a feature from the electromagnetic assembly; that membership is controlled
only by **Use** in the parts list. A body mesh used for shadowing is likewise kept at full
physics resolution even if it is drawn with fewer facets. Nothing under **Display**
changes an input, the placement checks, shadowing, or the assembled RCS.

A 3-D part at points requires compatible 3-D feature-minus-skin channels (VV, HH, and
reciprocal cross-polarization), at all azimuths. Line datasets require the TE and TM
2-D feature-minus-skin responses consumed by line expansion. No "delta" tag or
declaration is needed: any response with compatible units, conventions, and
grids is accepted. Coherent 3-D body responses can come from any
solver. A convention that is not stated is assumed from the selected body or feature
slot and recorded; a stated one that contradicts it is refused. The program never
conjugates, rephases, or rescales a field merely because an annotation differs.

The `.grim` extension identifies a data container, not the physical role of
its contents. Assembly checks dimensional units, numerical power/phase
consistency, polarization channels, and radar axes. A 2-D `sigma_2d`
response cannot be used directly as a 3-D `sigma_3d` body; a suitable 2-D feature
delta belongs in a line part for expansion along its placement CSV.
Placement skin
distance is displayed in inches (saved in meters); the safe
controls cap phase error at 90 degrees and provide a one-click reset to the
1 mm / 15 degree / 15 degree defaults.

Shadowing is geometric blockage accelerated on the full source mesh; it
does not add diffraction, creeping waves, or body-feature multiple scattering.
Line shadow rays start just above the highest skin under each line piece, and
level with the corners of the triangles there (at most 1/16 wavelength higher),
so a faceted curved surface does not hide the line lying on it. A straight segment
with a constant normal on flat skin is traced once, with exact visible lengths;
other segments use pieces of at most 1/20 wavelength.
Assembly is a coherent first-order reduced model. Production confidence still
requires representative clean/featured full-wave comparisons for each feature
family and the intended host/material/curvature/aspect envelope.

New embedded-BoR selections enable shadowing and can generate a revolved
shadow surface without an external mesh. Its radial sag is bounded by one
quarter of the active skin tolerance; its azimuthal normal rotation is bounded
by half the normal tolerance. The validation report records the actual mesh
and topology. The shadow choice of a saved vehicle is retained.

**Checks and options → Frequencies and angles** accepts frequency, azimuth, and
elevation values as a list or as `start:stop:step`; blank retains an entire axis. No interpolation
is performed. A note says which steps would follow every lobe of parts far from
the origin; finer body/library samples are still required to resolve their
intrinsic angular or frequency structure.

After saving, **Results** shows the RCS of the whole vehicle and of each part
along azimuth, at an exact stored frequency, elevation and channel. A table ranks
the parts by their average over the chosen angles, with peak and median, and says
how the vehicle's average changes when a part is left out. A part is one 3-D part,
one gap around the body, or all placements that share a response. Averages and medians
are taken in m² and weighted by angle. The part curves are computed again from the built plan, on a
worker, and are only shown when body and parts add up to the saved vehicle. The RCS
of all added parts together is `4π|ΔF|²`; it is not the dB difference between total
and body, which **Show the change from the body alone** draws instead. Saved results
can be added for comparison. Use the plot toolbar to save a figure.

Opposite declared time conventions (`exp(+jωt)` vs `exp(-jωt)`) stop a coherent sum,
subtraction, division, or mean (`coherent-mean` of **Join / Merge**). The convention
counts in `time_convention`, `phase_reference` and `amplitude_convention`, with `i` or
`j`, `ω` or `2πf`, and `exp(...)` or `e^{...}`. All tools read it the same way.
Opposite signs of the two-way range phase (`S~exp(-j*2*k*R)` vs `S~exp(+j*2*k*R)`)
stop the same operations. They count in `range_phase_convention`, `phase_law`,
`amplitude_convention` and `phase_reference`, and only if both files declare one.

GHOST 2-D `amplitude_version` is provenance, not an eligibility requirement.
Subtraction uses the supplied complex samples even with mixed or absent
versions. It records assumptions and preserves agreed declarations without
claiming that a mixed-version result was produced by the current solver.
An existing Assembly output can also be used in a later study. Known duplicate
feature instances remain rejected; without usable history, prior membership
cannot be checked automatically.

FREDDY nominal IBC CSVs contain `frequency_hz,resistance_ohm,reactance_ohm`;
dielectric CSVs contain `frequency_hz,eps_real,eps_imag,mu_real,mu_imag`.
GHOST reads both with and without the header and converts Hz to its internal
GHz scale. Signed imaginary parts are preserved. Seven-column uncertainty or
other analysis tables are separate artifacts and are not nominal material inputs.

## PPT reports

The **PPT** tab turns loaded GRIM datasets into consistent widescreen
PowerPoint reports. Its dataset check list is independent of the Plotting tab,
so report overlays can be reordered or changed without changing an active plot
or dataset-operation selection. **Use main selection** provides an explicit
one-click handoff when that is desired.

GRIM remembers the elevation, azimuth, polarization, azimuth band, and
frequencies you choose. If the checked datasets do not share one of them, a
notice below the dataset list and in the preview warning names what is missing
and what is used instead. The original choice returns when the datasets
support it again. The tab matches dataset axes only while it is open, and
leaving and returning keeps the preview unless a dataset in the report changed.

Choose a common polarization and elevation, then one of these fixed layouts.
When both co-polar channels are common, **VV and HH** creates separate VV and
HH plots in the same report instead of requiring a second export:

- **Azimuth — rectangular** or **Azimuth — polar**: one plot for each checked
  frequency, placed left-to-right in a fixed 3-column × 2-row grid. The seventh
  frequency begins at the first position of the next slide; unused positions
  stay empty instead of recentering the plots. GRIM initially checks the first
  six common frequencies and limits one report to 60 frequencies (10 slides),
  so very dense solver sweeps do not make the interface appear frozen.
- **Frequency sweep**: one full-width plot per slide at one elevation and
  polarization. The trace can use one exact common azimuth cut or a selected
  percentile across an inclusive azimuth band. A reversed Min/Max pair crosses
  the periodic seam. Band statistics use the same common stored azimuth samples
  for every overlay. They reduce finite nonnegative linear powers, including
  zero, before converting each frequency's result to its native dB unit.
  **Interpolate between percentile samples** is unchecked by default, selecting
  a nearest-rank observed power; check it to interpolate. The report recipe
  retains the
  choice, and the plot title identifies the method. Stored coordinates are
  matched without angular or frequency interpolation.
- **Exceedance — across azimuth**: one panel per checked frequency and
  polarization, at the selected elevation, in the same 3×2 layout. It shows the
  percentage of samples at or above each RCS level, with empirical steps
  and a fixed 0–100% probability axis. Overlays use exact common azimuth
  directions with equal sample weights. A direction stored twice follows the
  [azimuth rule](#azimuth-ranges-and-the-seam).
  Zero power remains in the population at negative infinity dB; invalid
  samples are excluded and noted on the panel. Frequencies are not pooled.
  Each statistical panel states its number of common azimuths and their range.
  GRIM warns when a dataset has directions the others lack, and counts them.
  Different steps and partial sweeps cause this. Because every sample counts the
  same, a part with finer steps, such as the nose, weighs more than its angle.
  GRIM warns of such uneven steps, here and for sectors and azimuth bands, and
  names the part. The statistics themselves stay those of the samples.
- **Azimuth sector statistics**: summarize those common directions in
  equal-width sectors starting at the common azimuth minimum. On a full circle
  a look stored again at the end belongs to the first sector. Choose mean
  power, median power, maximum, or a nearest-rank percentile, and a sector
  width from 1° to 360°. Each statistic is calculated in linear power before
  conversion to the displayed dB unit. Empty sectors are gaps; zero-valued
  statistics remain negative infinity and are noted rather than drawn at a
  fabricated finite level. Each frequency and polarization gets its own panel.

The statistical types support preview, PowerPoint export, PNG export, dataset
styles, and saved recipes. Configure them directly in PPT; **Use current
Plotting setup** continues to transfer ordinary angular/frequency cuts because
Plotting distributions can use different pooled populations and weighting. A
report draws every azimuth, elevation, or frequency between the first and the
last one, so a sweep with some left out in between isn't transferred. A polar
report draws every azimuth of its files, so Plotting must show all of them, too.
**Add Plotting figure** keeps such gaps and sectors. The other reports end at the
first and last selected sample if the file has more beyond them.

Selected datasets are overlaid within each plot. GRIM uses exact common fixed
axes without coordinate interpolation or extrapolation. Frequencies of different
files within 1 kHz of each other are the same, and so are azimuths within 1e-6 rad,
as when aligning. Of several close values, only the two that are each other's
closest match, whichever dataset comes first. Azimuths have the numbers of the
first dataset, as in Plotting: beside one from 0 to 360, a stored -10 is 350, so
both show the full circle and count in full. Report magnitude is taken from
stored linear power and converted with each dataset's native dBsm, dBke, or dB
convention. Report phase uses the dataset's declared
phase wrap, as the Plotting view does, and leaves zero-power or missing
samples blank rather than drawing 0°. Mixed report overlays label the axis **Mixed dB**
and show each source's unit in both plot and slide-header legends. A report
containing only 2-D data uses **Scattering Width (dBke)**.
Zero-power percentile results are retained numerically as negative infinity
in dB and are omitted from the finite plotting area.
**Shared automatic** vertical scaling is the default and is
calculated once across the complete report. Samples more than 60 dB below
their curve's median, such as numerically zero fields, do not stretch it; the
same rule applies to an automatic distribution level axis. A preview warning
gives their count and lowest level, and a fixed scale can show them. Either axis can instead use one
fixed minimum, maximum, and major-tick step across every plot. Horizontal
settings are retained separately for azimuth, elevation, frequency, and
distribution levels. Distribution probability axes stay at 0–100%, and
tick settings change only the view—not the dataset samples. Dataset legends
can appear once across the slide header, inside every plot, or not at all; the
master header legend is the default and follows the dataset order above.
From the seventh dataset on, the default colors repeat with another line
pattern, unless you chose one for that dataset.
Dataset rows can be dragged only to insertion positions; reordering preserves
every row, check state, and stable dataset identity. Slide footer/page furniture
is left to the selected PowerPoint master rather than duplicated by GRIM.
Azimuth-band percentiles are sample-weighted across the finite common stored
angles; the plot title reports the common sample count and, if some samples are
invalid, how many each frequency has left. A direction stored
twice, such as 0° and 360°, counts once, and limits outside the dataset's
stored angular convention are rejected instead of silently reinterpreted.

The report header matches the team slide standard: the title box is 11.82 in ×
0.36 in at X=0.76 in, Y=0.42 in. Plot rows begin at X=0.47 in, Y=1.09 in. The
master legend begins at X=0.76 in, Y=1.05 in and is explicitly layered above
the slightly overlapping plot images. Titles inside the plot images are placed
below that legend. The same title and header alignment is
used for frequency-sweep slides.

To put several plot types in one report, build a **deck**. **Add to deck** keeps
the current plots as a section under the current slide title. Change the
settings and add the next section, then drag sections to reorder them, select
and **Remove** them, or double-click one to show it. **Add Plotting figure**
adds the figure last drawn in the Plotting tab, such as a waterfall, delta map,
range plot, or ISAR image, as one full-size slide. It is redrawn at slide size
on a white page; a plot background chosen under **Plot Colors** is kept. If the
last plot chosen was refused or interrupted, the canvas still shows an older
one, even if both are of the same type, so GRIM asks for it to be drawn first
instead of copying the wrong plot.
**Preview deck** shows every section, and both exports write what the preview
shows. **Build Preview** returns to the current settings without changing the
deck. Sections are finished slides: each keeps the data, title, and vertical
scale it was added with, and is marked if its datasets later change. A figure
is marked if they changed or were renamed after its plot was chosen, so draw it
again in the Plotting tab before adding it again. Recipes store the current settings, not the deck,
and it is lost when GRIM closes. If no PowerPoint file or PNG folder that GRIM
wrote holds the deck as it is now, GRIM asks before it closes: slides were added,
removed or moved, or a later export has replaced the file. **Export deck** writes
the PowerPoint report and then closes GRIM. **Keep GRIM open** ends the wait, for
instance if PowerPoint doesn't answer, and the export goes on. GRIM also stays
open with the deck if that export fails or is canceled, or if it has a warning
about the report.

**Build Preview** renders the real 16:9 slide geometry used by export. Review
pages with Previous/Next, choose either a fresh blank deck or a widescreen 16:9
`.pptx`/`.potx` template, and then select **Export PowerPoint**. GRIM includes
`templates/GRIM_Report_Template.pptx` as an editable starting point and selects
it automatically when that file is present. It provides the named custom
layouts **GRIM Azimuth 3x2** and **GRIM Frequency Sweep** under **GRIM Report
Master**. The two layout fields can instead name layouts in a team template;
use `Master :: Layout` when a bare layout name is duplicated across masters.
Leave an individual layout field blank to add that slide family with
PowerPoint's generic blank layout, or clear the template path to create a fresh
deck.

The bundled template's two example slides make alignment easy to inspect and
prototype on a PowerPoint-equipped machine. They are positioning guides: GRIM
removes those seed slides during export after the report slides have inherited
their named layouts. Only styling or graphics placed on the master/layout are
inherited. When a named custom layout supplies a title placeholder, GRIM fills
that placeholder without replacing its master typography or placement, and
only reduces the font size of a title that would overflow it;
layouts without one use the documented GRIM title rectangle. Keep the title
placeholder above 1.05 in from the top of the slide, where GRIM's legend and
plots begin. The title boxes of PowerPoint's own designs often reach lower, and
**Check PowerPoint and template** tells you if yours does, or if its text
doesn't wrap. After an export GRIM names the slides whose title still runs past
the title box of the template. Legend and plot
rectangles retain their fixed coordinates. Report any desired coordinate
changes after tuning the examples.

Export writes to a staging file and replaces the requested output only after
PowerPoint succeeds. A report that is open in PowerPoint or read-only can't be
replaced; GRIM says so before it starts. If an export fails and its staging file
can't be deleted, the message names that file. A warning names GRIM's temporary
folder if the pictures of the plots can't be deleted. A slide title that is too
long for its line gets a smaller font, in the preview as well as in the report.
A warning beside the preview names a title that doesn't fit even then.
An existing output requires explicit replacement confirmation. If another program
saves a file there during the export, GRIM keeps that file, even if you agreed to
replace the earlier one. The preview
shows GRIM content on a white page; a custom template's theme and master
graphics appear only in the exported PPTX, which should be reviewed before use.
GRIM will not close while an export is running. Export closes only the temporary
report presentation created by GRIM; presentations already open in PowerPoint
and PowerPoint's application-level visibility and alert settings are preserved.
That includes the template: GRIM works on a temporary copy of the saved file, so
save your changes to the template before an export that should show them.
GRIM never issues PowerPoint's application-wide **Quit** command.

To save the report's images separately, select **Build preview**, then
**Export PNG images…** and choose a destination folder. GRIM creates a new
dated report folder containing numbered slide folders. Each plot filename
includes its order, plot type, and cut/frequency/polarization caption; any
shared slide legend is saved as `legend.png`. A `manifest.json` preserves the
full titles, axis units, dataset labels, and image paths. All report pages are
exported using the same PNG renderer, resolution, and styles as PowerPoint.
Template/master artwork is not included. Existing exports are preserved, and
a failed export does not leave a partial report folder.

The slide preview and PNG export use GRIM's normal NumPy/Matplotlib/PySide
dependencies; neither requires `python-pptx`, PowerPoint, or a template.
PowerPoint export currently requires Windows, desktop Microsoft PowerPoint, and
the `pywin32` COM bridge. The distribution's setup installs `pywin32` from
[requirements.txt](../../requirements.txt); a development
interpreter that lacks it needs:

```powershell
python -m pip install pywin32
```

## GHOST integration

The GHOST tab loads the authoritative backend from
`tools/GHOST/ghost_backend`. `GHOST_BACKEND_PATH` remains an optional development
override. Solver exports are routed into GRIM's existing dataset loader.

The PO Solver and Full Wave tabs have their calculations in `GRIM_Backend/po/calculation`, and the
Assembly tab in `GRIM_Backend/assembly/calculation`. They use the solvers and fields of that backend.

## FREDDY integration

The FREDDY tab loads the authoritative planar-material tool from
`tools/FREDDY`. `FREDDY_ROOT_PATH` is an optional development override. FREDDY
analyzes material stacks and exports GHOST-compatible IBC or material CSV
files; it does not calculate finite-object RCS and does not produce `.grim`
files. Its CSV outputs therefore are not routed into GRIM's RCS dataset table.

FREDDY Inverse Design supports stop/keep/resume, while Material Mix can stop
and discard incomplete results. Ordinary analysis/export jobs run to completion.
GRIM blocks application close while a job runs so the shared process cannot be
torn down partway through a calculation.

FREDDY's searchable **About & Guide** describes every plot family and gives
mode-specific workflows with expected results. **F1** opens the workflow of the
active mode, or the plot catalog on a Results page. Analysis Results include
a sortable reflection margin and **Export comparison CSV…**, preserving the
completed run's context, target, band, bound, and sample identity.

FREDDY's **Material Explorer** is a read-only comparison workspace for measured
permittivity/permeability CSVs. It is available in both embedded and standalone
FREDDY, uses native file frequency grids, and does not alter the solver stack,
project dirty state, or current GHOST attachment.

## HPC scripts

Use GHOST's `run_hpc_monostatic.py` for 2D sweeps and
`run_hpc_bor_monostatic.py` for BoR sweeps. Both live under
`tools/GHOST/ghost_backend/`. Their local counterparts are
`run_local_monostatic.py` and `run_local_bor.py`. Configure geometry inputs,
frequency/angle grids and resources in the driver's CONFIG block; 2D solver
settings are automatic. BoR drivers also accept a validated JSON
configuration.

The [HPC guide](../../tools/GHOST/RUN_PROFILES.md) covers submission, scheduling,
resuming interrupted runs, and the bundle CLI for packaging portable BoR
inputs on Windows and staging them on Linux. Use cluster tools to monitor and manage
jobs. Transfer completed `.grim` files locally, then open or drop them into
GRIM to inspect the results.

## Record Actions

The **Record Actions…** button below the dataset file buttons opens a reusable
workflow recorder. No Python is required:

1. Select one example dataset, open **Record Actions…**, name the recipe, and
   click **Record new workflow**.
2. Perform dataset operations normally. Each successful result is selected
   automatically so the next operation continues from it.
3. Click **Stop Recording**, review the steps and their parameters, then select
   one or more target datasets and click **Run on selected datasets**.

Replay runs the entire chain independently on each target in the background,
creating a new final dataset per successful target. Originals remain unchanged.
The existing **Cancel Job** button stops replay without publishing partial
results. Failures identify the dataset and step; other valid targets can finish.
Use **Save As…** and **Load…** for portable `.grim-actions.json` recipes. The last
recipe is also retained between app sessions.

Supported actions include Crop / Slice, Regrid, Decimate, Statistics/Percentile,
Mirror, Wrap, Shift, Round, Offset, Flip Phase, Time Gate, Phase Center,
Medianize, Duplicate, and axis/unit conversions. Resolved coordinates retain
the recording's native axis units; targets must have matching axis units.
Operations requiring multiple input datasets, such as Align and coherent
combination, stop recording with an explanation. Review and explicitly choose
**Keep only the recorded steps** to reuse a partial recording. Plotting,
overlays, navigation, file actions, and solver tools are outside this recorder.
The separate Python recorder continues to capture its existing supported actions.

## Python recorder

The Python tab shows a readable script for successful dataset manipulations,
dataset saves, and supported rectangular/polar azimuth, frequency,
elevation-sweep, and ISAR plot creation/export. PBP, Hold overlays, and other
plot modes are noted in a comment rather than emitted as falsely equivalent
code. Use **Copy** or **Save As…** to run the same work headlessly. The recorder
ignores selection gestures, tab changes, zoom/pan, and non-dataset tool
workflows.

A comment names what the script leaves out: a Mask Cut, exports as CSV, PIO or
PTM, saving a dataset that no step of the script makes, and axis limits that
were typed or zoomed before **Export Plot**. Steps after such a save load the
file that GRIM saved.

**Clear** empties the script only. The next step loads each file again as GRIM
did, with the confirmed frequency unit, the region, and the memory options.

A script loads its files by name, and a solver or a save can replace a file
under its name. Before each file, `check_source_file(...)` compares the size and
time with those of the file that GRIM loaded:

- If GRIM saw the file being replaced, for example because two results were
  loaded under one name or a result was saved over its own input, the script
  stops with a message and saves nothing from there on. Put the earlier file
  back, or give it a name of its own and use that name in the script.
- If the file changed only later, the script goes on with the file as it is
  now and gives a warning.

Recorded ordinary line plots retain every selected polarization and each
dataset's native sample spacing, including mixed dB overlays.

Crop / Slice, Regrid, Stitch, and phase wrapping are replayed with explicit
`crop_dataset`, `regrid_axis`, `stitch_datasets`, and `wrap_phase`/`RcsGrid`
calls. Recorded crop ranges, explicit regrid coordinates, stitch operand order
and policy, metadata assumptions, and wrap interval are therefore visible in
the script. Audit is diagnostic rather than a dataset mutation, so it is not
added to the manipulation chain; use the headless `--audit` report when a
machine-readable replay check is required.

## Dataset files

Files can be dropped onto the main dataset table. The shared loader accepts
`.grim`, native flat `.csv`, SENTRi `.csv`/`.txt`, CST `.csv`/`.cst_data`,
theta/phi `.txt`, `.out`, Pioneer `.pio`/`.cmplx_di`, legacy `.ptm`, and Xpatch
`.ss` files. Folder and headless loads use the same extension registry.

Text tables are read as UTF-8 (with or without a byte-order mark) or as UTF-16
when the file starts with a UTF-16 byte-order mark. Any other encoding (for
example a Windows-1252 `°` in a header) fails with an error naming the file and
asking for it to be saved as UTF-8; the bytes are never guessed.

`.out` files take their polarization from a `# polarization:` comment or, if
absent, from one `HH`, `VV`, `HV`, or `VH` token in the filename (for example
`target_HV.out`). A filename naming several different channels is rejected
unless the file's comment declares the channel; with neither, the channel loads
as `NA`.

Saved and exported filenames (`.grim`, CSV, `.pio`, `.ptm`) are derived from
the dataset name but always use plain printable ASCII, so external programs
can open them. Symbols are spelled out (`→` becomes `-to-`, `°` becomes `deg`,
`÷` becomes `div`, `Δ` becomes `Delta`), accents are dropped, characters that
Windows forbids become `_`, and reserved device names such as `aux` get a
trailing `_`. The name shown in the dataset table is unchanged.

Xpatch `.ss` imports retain the documented GHz frequency values and interpret
each binary signal record as one angular look with frequency-varying
VV/VH/HV/HH complex samples. Saving the imported dataset as `.grim` maps those
records into GRIM's azimuth/elevation/frequency/polarization grid without
transposing the physical axes or applying a frequency-magnitude heuristic. The
complex samples are calibrated scattering amplitudes: |sample|² is 3-D RCS in
m², so imports are labeled `sigma_3d`/dBsm and behave like any other absolute
RCS dataset for plotting, export, and calibration.

Generic theta/phi TXT input (CST farfield ASCII) requires a unit-bearing column
header and either an explicit `frequency_ghz=` argument or a unit-qualified
filename such as `f=10GHz`; headerless column order and unitless filename
numbers are not guessed. Its angles use the same mapping as the CST wide
reader: azimuth is `Phi` wrapped to [-180°, 180°) and elevation is
`90° - Theta` (`Theta` must lie in [0°, 180°]). `Abs(Theta)`/`Abs(Phi)` are the
theta (V) and phi (H) receive components of the scattered field for a single
excitation, which the file does not name. Pass
`load_theta_phi_txt(..., incident_polarization="V")` (or `"H"`) to label them
`VV`/`HV` (or `VH`/`HH`), receive letter first as in the CST wide and SENTRi
readers. Without that declaration the channels load as `THETA` and `PHI`, not
as co-polarized `VV`/`HH`. `Abs(RCS)` loads as a magnitude-only `TOTAL`
channel. Power and phase are stored in float64.
Pioneer PIO input likewise requires explicit X/Y axis units. Elevation values
default to degrees when ElevationUnits is absent or blank; an explicit elevation
unit is honored independently of the X axis unit. Explicit XVals/YVals are
authoritative: conflicting or invalid redundant Start/Stop/Step summaries are
noted in dataset history and do not prevent loading. Explicit coordinates must
still match the declared sample count and contain finite, valid sweep coordinates.
When explicit values are absent, the summary fields must define a consistent
axis. A closed
full-turn azimuth sweep is
stored half-open: GRIM keeps the opening measurement and removes the repeated
closing row by periodic equivalence, even when the seam is an arbitrary measured
angle such as -178.84 degrees rather than exactly 0/360 or -180/+180. PIO export
applies the same rule. Other descending axes are accepted only when strictly
monotonic and are reversed together with their sample matrix.

`RcsGrid.read_SENTRi()` (also exposed as `GRIM_Backend.scripting.api.read_SENTRi()`) is the
named CREATE-RF SENTRi entry point. It recognizes compact MHz `pp/tt/pt/tp`
columns and descriptive Hz columns from multiple SENTRi versions. Descriptive
headers may use `Scat-Inc` RCS labels with legacy phases (for example,
`RCS PhiScat-ThetaInc` and `Phase Phi-Theta`) or explicit `Inc-Scat` labels for
both RCS and phase (for example, `RCS ThetaInc-PhiScat` and
`Phase ThetaInc-PhiScat`). Both examples map to `HV`; the reciprocal pair maps
to `VH`. Columns are matched by name, including when magnitudes and phases are
grouped separately, and header spacing, case, hyphens, and underscores are
normalized. SENTRi is not treated as CST. Its mapping is
native `elevation=Theta`, and GRIM stores the reported coherent phase with its
original sign. Phi sweeps contained within 0°–180° retain the positive 180°
endpoint, so a 0°–180° import stays in that order in the GUI. Other sweeps use
the signed [-180°, 180°) interval. Closed 0°/360° and -180°/+180° sweeps are
deduplicated at their canonical seam azimuth, with the source 360° or +180° closing record taking
precedence regardless of row order. The four channels map to `VV=tt`, `HV=pt`,
`VH=tp`, and `HH=pp`. Generic unitless theta/phi tables are not guessed to be
SENTRi. The normal two-row export—parameter names followed by an explicit
`Hz`/`MHz`, `deg`, `dBsm`, `deg` units row—is validated and the units row is
excluded from the samples; older header-plus-data exports remain supported.
A recognizable vendor-family header commits dispatch to the SENTRi
reader, while all 11 required columns must be present for the file to load;
damaged/partial SENTRi files therefore fail instead of falling through to a
looser numeric-text reader.

SENTRi exports use `exp(+jwt)`, reference the global coordinate origin, and
remove the outgoing `exp(-jkr)/r` factor. Incoming propagation is opposite the
outward look direction, with unchanged theta/phi polarization vectors. The
importer records these field conventions, including the polarization basis
(`earth V/H`: V is the theta vector, toward decreasing elevation, and H the phi
vector), without conjugating phase or changing polarization signs. Stored RCS
remains `sigma_3d`; Assembly recovers physical amplitude as
`sqrt(sigma_3d / (4*pi)) * exp(j*phase)`.
Existing saved imports carrying the recognized SENTRi source, phase, and
polarization mappings can supply missing field declarations during Assembly
without rewriting the input file. Convention annotations are advisory in the
default profile; numerical coordinate conversion remains necessary.
Assembly retains all four SENTRi polarization channels, adding the reciprocal
feature cross-polar contribution to both VH and HV without discarding either
measured body channel.

Import does not silently change SENTRi geometry. Select the loaded dataset and
use **Dataset Operations → SENTRi El→GRIM** when a conventional signed elevation
axis is needed. The exact mapping is `GRIM elevation = 90° - SENTRi Theta`, so
waterline is 0°, top-down is +90°, and bottom-up is -90°. GRIM stable-sorts the
new elevation axis and applies the same permutation to power, phase, and aligned
sample metadata; it performs no interpolation and does not change phase.
The converted dataset is stamped with the Production Assembly radar-coordinate
contract so it can be used directly as a body for line and point feature
placement. Accepted endpoint roundoff is normalized before grid construction,
preventing near-zero/360° seam bins or elevations just outside ±90°.

`RcsGrid.read_CST()` (also exposed as `GRIM_Backend.scripting.api.read_CST()`) is the named
CST entry point. It recognizes both the wide theta/phi export and row-oriented
`Elevation(deg), Azimuth(deg), Frequency(GHz), Polarity, Magnitude(dBsm),
Phase(deg), IQ` data. `load_theta_phi_csv()` remains as a compatibility alias;
native GRIM flat CSV is intentionally a separate format. When IQ parses, its
complex value is authoritative and the magnitude/phase columns are checked as
rounded redundant values; explicit magnitude/phase are used only as fallback
for an opaque vendor IQ token. A full sweep may contain both -180 and +180;
GRIM merges those seam aliases when their complex samples agree and rejects a
conflicting pair. CST headers must state their angular, frequency, RCS, and
phase units explicitly; generic `Abs(field)` tables, radian columns, and
headerless/order-guessed data are rejected rather than interpreted as RCS. In
a `.cst_data` header, any phase or magnitude column that is not
`Phase(deg)`/`Magnitude(dBsm)` (for example `Phase(rad)`, a unitless `Phase`,
or `Magnitude(m^2)`) is an error instead of being dropped. In both CST layouts
a data row with fewer fields than the header is rejected with its line number.

PTM import/export preserves complex IQ and writes one file for each selected
elevation/polarization slice. Use **Export as → PTM (.ptm)…** from the dataset
context menu. The interpreted legacy framing requires a 3-D `sigma_3d` field,
phase, a uniform aspect axis, a positive strictly increasing uniform frequency
axis, at least 37 frequency samples,
and a documented `VV`, `HH`, `VH`, or `HV` polarization. PTM aspect and pitch
load directly as azimuth and elevation, and export writes the selected
elevation as the PTM pitch; no coordinate conversion happens in either
direction. Header roll/tilt are kept as PTM metadata only and are never
applied as rotations. PTM I/Q is `exp(+jwt)` and the header has no field for
another convention: exporting a dataset that declares `exp(-jwt)`, in any field
where ISAR reads it, conjugates the samples on write and emits a `UserWarning`;
an unrecognized or contradictory declaration is refused. PIO has no such field
either, and its export does the same. PTM
samples are stored as float32, so a sample with |I| or |Q| above the float32
maximum (about 3.4e38) is refused rather than written as infinity.
Because no formal PTM
specification or known-good sample accompanied the reference code, byte-level
interoperability with the originating program remains provisional until it is
checked against one real file in each direction.

## Range calibration

The Dataset Operations panel has a **Range Cal** button for complex
substitution calibration. Select one or more measured DUT rows, then choose a
loaded measured calibration target and a loaded trusted complex exact/reference
response in the dialog. For signed offset `ΔR`, positive when the measured
calibrator is farther from radar than the DUT reference plane, GRIM applies

```text
Aout = Adut * Aexact * exp(-j*4*pi*f*ΔR/c) / Ameasured_cal
```

where `|A|² = sigma_3d`. All inputs must contain complex `sigma_3d`/dBsm data
on the same frequency axis. Every DUT polarization must exist in both
references; extra reference channels are ignored. Angular axes must match exactly;
a singleton calibration look may be broadcast only when the user explicitly
enables it. GRIM performs no interpolation, averaging, phase unwrapping, or
automatic range estimation. Calibration nulls (a zero measured calibrator or a
zero exact standard, which carries no information about the system response),
missing complex samples, and
corrections above the selected gain limit are masked per bin and counted; the
operation stops only if no calibratable bins remain. A DUT, measured
calibration, or exact reference with no known nonzero complex sample
(magnitude-only data) is refused. Incompatible axes, units,
quantities, or an explicit opposite phase sign (time convention, or a positive
two-way range phase declared through `range_phase_convention`/`phase_law`)
still fail, and so does a `time_convention` that GRIM does not recognize. The calculation runs in GRIM's dataset
worker so large sweeps do not block the GUI, and GRIM will not close while it is
active. Selecting the measured and exact roles expresses the calibration intent.
Unavailable acquisition or phase-center metadata is recorded as assumed rather
than requiring a checkbox. The result has the V direction that the DUT declares, or
else the measured calibration, and the sign of VH/HV is changed if a reference
declares the opposite one. If neither of the two declares any, their direction
cancels out, and the result declares that of the exact reference. Recalibration is allowed and retains the prior Range
Cal record in provenance.

The exact response is supplied as a dataset so a cylinder, sphere, dihedral,
or another appropriate standard can be used. GHOST's analytical cylinder
reference is an infinite 2-D `sigma_2d` solution and is intentionally not used
as a finite 3-D range-calibration standard. A symmetric cylinder's theoretical
cross-pol response is zero, so use/slice to VV and HH unless the selected
standard supplies a valid nonzero cross-pol reference; channels whose exact
standard is zero are returned masked, not as fabricated nulls. Range-calibrated outputs preserve
the complex result and provenance but drop stale solver/certification metadata.

## Support-referenced difference in scripts

Take two phase-coherent measurements, one of the target on its support and one of
the support by itself. In the window, **Dataset Operations → Coherent -** subtracts
them: select the target on its support first, then the support. A script can call
`support_referenced_difference` instead:

```python
from GRIM_Backend.scripting.api import load_dataset

target = load_dataset("target_on_support.grim")
support = load_dataset("support_only.grim")
target.support_referenced_difference(support).save("difference.grim")
```

Both make the same subtraction:

```text
A_difference = A_target_plus_support - A_support_only
```

Angles, frequencies, and units must be identical; nothing is interpolated. Signs of
VH/HV, moved phase centers, and channels are treated alike, too. The script call
also refuses files whose declared setups contradict each other, such as different
measurement geometries or calibration IDs; **Coherent -** subtracts them. Both refuse
opposite time conventions and opposite two-way range-phase signs. Missing
declarations are recorded as assumptions. The result of the script call stores the
two roles, content hashes of both inputs and the result, the finite coverage, the
energy before and after, and the coherence of the two inputs.
`GRIM_COHERENT_WORKING_SET_MB` limits the memory of both, and a script can pass
`maximum_working_bytes`.

This is intentionally called a **support-referenced difference**, not pylon
removal or a free-space target reconstruction. Two-file subtraction cannot
recover target/support coupling, support shadowing, multiple-bounce terms, or
acquisition drift. Those limitations remain even when the algebraic closure
residual is zero.

## Headless interface

```powershell
python GRIM_Backend/run_headless.py a.grim b.grim --operation coherent-add -o sum.grim
python GRIM_Backend/run_headless.py --folder results --pattern "*.grim" --operation join -o joined.grim
python GRIM_Backend/run_headless.py first.grim second.grim --operation stitch --stitch-policy priority-first --tol 1e-6 -o stitched.grim
python GRIM_Backend/run_headless.py repeated-1.grim repeated-2.grim --operation stitch --stitch-policy coherent-mean -o coherent-mean.grim
python GRIM_Backend/run_headless.py a.grim b.grim --audit
python GRIM_Backend/run_headless.py --folder results --pattern "*.grim" --audit -o audit.json
```

Coherent operations require compatible axes, units, polarizations, dimensional
RCS quantity, and at least one common usable complex sample. A 2-D `sigma_2d` field cannot be
coherently added directly to a 3-D `sigma_3d` body; it must first go through
the line-expansion placement workflow. When inputs do not declare a phase
center, time convention, or polarization basis, coherent work uses the
available complex samples, masks unusable cells, and records missing facts
without fabricating values. The channels are matched by name, so their order may
differ. Opposite declared time conventions or range-phase signs are refused. Other
conflicting convention annotations are also advisory; the arithmetic applies no
inferred field conversion. Only a declared V direction opposite to the first
input's changes samples: the sign of VH and HV (see **Join / Merge**).
`--attest-coherent-metadata` can record a stronger user statement but is not
required for normal operations.

Headless stitch accepts the same `priority-first`, `priority-last`,
`power-mean`, and `coherent-mean` policies as the GUI. `--tol` controls numeric
coordinate matching and `--max-gib` caps the estimated dense working
allocation. `--audit` takes precedence over combination: it loads and audits
each raw input independently, creates no derived dataset, and writes JSON to
stdout unless `--output` names a separate report file.

The recorder's helpers can also be used directly without Qt:

```python
from GRIM_Backend.scripting.api import load_dataset
from GRIM_Backend.scripting.workspace import crop_dataset, regrid_axis, stitch_datasets, wrap_phase

source = load_dataset("source.grim")
cropped = crop_dataset(source, frequency_range=(8.0, 12.0), frequency_stride=2)
regridded = regrid_axis(cropped, "frequency", start=8.0, stop=12.0, step=0.25)
wrapped = wrap_phase(regridded, mode="0_360")
stitched, report = stitch_datasets(
    wrapped,
    load_dataset("extension.grim"),
    policy="priority-first",
    return_report=True,
)
```

Helper crop/regrid coordinates are in each dataset's native axis units. These
helpers return derived grids in memory; call `.save(...)` explicitly when an
artifact should be published.

Edit-and-run examples for strict folder joins, Cartesian azimuth sweeps,
frequency sweeps with optional azimuth-band percentiles, and unit-aware
coordinate/index queries are in [`examples/`](../examples/README.md). Each script
has a hard-coded settings block near the top and takes no command-line options.
The examples use the same validated loaders and numerical paths as GRIM rather
than duplicating file or plot parsing logic.

### Settings simplification

Azimuth interpolation is available for coherent ISAR only; Composite ignores
any previously selected coherent interpolation grid. Range images retain their
formation amplitude; no hidden peak-normalization option is applied.
Sector statistics use explicit paired azimuth/frequency boxes exclusively;
the former sector-text and separate frequency-group settings are removed.
