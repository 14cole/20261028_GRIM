# FREDDY

FREDDY evaluates one-dimensional, infinite-planar material stacks. It computes
TE/TM reflection, transmission, absorption, and front-face input impedance for
frequency-dependent dielectric/magnetic layers and zero-thickness resistive
sheets. Layers are ordered from the incident side to the backing.

FREDDY does **not** calculate finite-object radar cross section or dBsm. Its
metal-backed impedance export can be used as a planar equivalent boundary
condition by the companion GHOST RCS solvers when that physical approximation
is appropriate.

## File Converter

Choose **File → File Converter…** in FREDDY (standalone or embedded in GRIM).
Open or drop a CSV, TXT, DAT, ASC, ASCII, or TSV table. The preview supports
comma, tab, semicolon, and whitespace delimiters, optional headers, skipped
preamble lines, UTF-8/BOM and Windows-1252 text, and Fortran `D` exponents.
Blank lines and full-line `#`, `%`, `!`, and `//` comments are ignored.

Each output row lets you label a variable, choose its source column or a
constant for every row, and select its input/output units. Uncheck unwanted
columns. Frequency conversion supports Hz, kHz, MHz, GHz, and THz in both
directions; angles support degrees/radians, with length, time and impedance
units also available. **As written** preserves a column without conversion.
No frequency unit is inferred from the size of a number. **Flip sign**
multiplies a column by −1.

Use **Preview conversion**, then **Convert and save…** to write a new table.
Converted headers include units, such as `frequency_ghz`. All rows are checked
before the output is published; a failure leaves an existing output untouched.
The source cannot be used as the destination. For a FREDDY material file,
label columns `frequency`, `eps_real`, `eps_imag`, `mu_real`, `mu_imag`, choose
Hz output for frequency, and select comma output. Missing relative permeability
columns can be constants `1` and `0`. The resulting header is
`frequency_hz,eps_real,eps_imag,mu_real,mu_imag`. FREDDY rejects positive
imaginary parts as gain. If the source lists loss as positive numbers, check
**Flip sign** for `eps_imag` and `mu_imag`.

## Launch

Follow the [Windows or Linux setup instructions](../../README.md), then select
**FREDDY** in the main GRIM window.

The embedded tab and standalone window use the same authoritative code in
this directory. Inverse Design supports **Stop and keep best** and resume;
Material Mix supports stopping with incomplete results discarded.
**Thickness** supports stopping while retaining the previous completed study. Ordinary
analysis/export jobs run to completion. GRIM prevents closing while a job is running.

**User-defined constant layers:** choose **Add Layer → Material source →
Constant εr / μr (all frequencies)**. Enter the four relative-property components
(εr real/imaginary and μr real/imaginary) and thickness. For example, εr = 6 − 0.8j
and μr = 1 − 0.1j means inputs `6`, `-0.8`, `1`, `-0.1`. Negative imaginary values
represent passive loss. Values must be finite and the complex ε/μ magnitudes
must be nonsingular, using the same validation as material CSVs. These isotropic
values are applied directly at every frequency and saved in the project; no
temporary material CSV is created. Constant and measured layers can share a
stack. Impedance, Off Angle, Thickness, IBC Batch, inverse design, and coating
checks support both. Material Explorer continues to inspect measured CSVs.

**About & Guide** is the single home for application help, angle and polarization
conventions, material definitions, and result interpretation. Search its topic
list for a plot or task. Mode-specific workflows explain setup, the expected
response, how to make a decision, and the next step. Plot catalogs cover sweep/IBC
views, inverse candidates, blend targets, and Material Explorer. **F1** opens the
workflow of the active mode, or the plot catalog on a Results page. Thickness
describes its plots in its workflow. Workflow links open Setup while preserving
inputs and completed results. The guide fills the workspace without layer controls
or plots. File and View actions remain in the menu bar.

**Compute** in Impedance and Off Angle only plots. **Export IBC CSV…** or
**Export angle CSV…** above the plot writes the displayed run to a file. IBC Batch
is itself an export and writes its files at once.

Results show **Setup changed since this run** when the layers, the settings or the
contents of a material file are no longer those they were computed with. The line
goes away with a new run or when the change is undone. It is checked when a page,
FREDDY's tab in GRIM or the window is opened again. Material Mix empties its results after a change on its
page, so there the line stands for a changed material file.

Rarely needed settings are under **Advanced**, which is closed at first: tolerance
cases in Impedance and Off Angle, added frequency rows in Impedance and IBC Batch,
the number of kept candidates, tolerance percentages and recovery file in Inverse
Design, the search settings in Material Mix, and the comparison limit and band in
Results. Setup pages open it by themselves for a project that uses these settings.

Analysis Results also offer **Export comparison CSV…** in the plot toolbar.
The report includes every sampled thickness/angle, reflection basis and bound,
target/band, passing bandwidth and coverage, worst reflection, passing margin,
full-sweep sampled null frequency, output path, and captured run/stack context.
The sortable **Margin (dB)** column is target minus worst reflection: a
nonnegative value passes the entire selected band. Span displays compare nominal
reflection. These reports are analysis records, not nominal IBC inputs. Figure
display reduction and table sorting do not change exported samples or row identity.

Dense Off Angle and Thickness sweeps retain NumPy grids and update tolerance
bounds in place instead of repeatedly boxing arrays into Python lists. Shared
material paths are read once per stack load and refreshed on each later run.
Unchanged comparison tables and nominal band metrics are reused during plot
changes. The public computation API still returns lists unless array output is
explicitly requested.

For a standalone window on Windows, double-click `Launch_FREDDY_GUI.bat` or
run the following from this directory:

```text
py -3 -m pip install -r requirements.txt
py -3 impedance_gui.py
```

For a standalone window on Linux, activate the GRIM environment and run
`python tools/FREDDY/impedance_gui.py` from the distribution root.

`FREDDY_ROOT_PATH` is an optional GRIM override that can point the
embedded tab at another FREDDY root. The Windows launcher first uses the
repository-root `.venv`, then an active `VIRTUAL_ENV`, then a system Python;
FREDDY does not require a separate environment under `tools/FREDDY`.

FREDDY output is CSV, not `.grim`: save a three-column IBC impedance file or a
five-column material file for GHOST. In integrated GRIM, **Export and attach to
current GHOST geometry** accepts only a nominal PEC-backed IBC or nominal material
export. GHOST must already have an active saved/loaded `.geo`; the handoff
validates and copies the file beside that geometry, then you press **Save
Geometry** to persist its reference. When the layers, frequencies, backing or the
added-rows option have changed since the IBC was computed, or the file itself has
changed since the export, GRIM asks before attaching it. Off-angle, thickness,
uncertainty, and other analysis CSVs cannot be attached through this action. GRIM
deliberately does not load any FREDDY CSV into its RCS dataset table.

## Demo material presets

**Add Layer → Preset material → Use** and Material Mix's component dialog
include four synthetic examples alongside the Air reference:

| Preset | Useful for testing | εr model (high, strength, relaxation GHz) | μr model |
| --- | --- | --- | --- |
| Demo: Low-loss dielectric | Dielectric spacing and thickness resonances | (2.1, 0.1, 20) | 1 |
| Demo: High permittivity | Stronger impedance mismatch and thinner resonances | (8, 2, 30) | 1 |
| Demo: Lossy dielectric | Absorption and multilayer matching | (3, 7, 8) | 1 |
| Demo: Magnetic loss | Combined electric and magnetic loss | (2.5, 1.5, 12) | (1, 2, 6) |

These are illustrative passive Debye models, not measured commercial materials.
For each parameter tuple, the response is `high + strength / (1 + j*f/relaxation)`
with frequency in GHz, using FREDDY's `exp(+jωt)` convention (negative imaginary
parts indicate loss). CSVs cover **1 MHz–1 THz**, with 80 intervals per decade;
FREDDY interpolates the stored samples.

For a quick multilayer trial, add a low-loss layer and a lossy or magnetic layer,
then set each layer's thickness minimum, maximum and step in **Thickness**.
Import that stack into **Material Explorer** to compare its material properties.

## Material Explorer

Use **Material Explorer** to compare any number of validated five-column
material CSVs without changing the FREDDY layer stack or running a solver. Add
files directly, drag them onto the explorer, bring in the current stack or
Material Mix inputs, or add the bundled Air reference. The workspace plots the
stored real and imaginary relative permittivity and permeability on each
file's native frequency grid. It also provides a compact range/coverage table
and a lazy raw-value table that remains responsive with large files. A
same-frequency view compares every material in one row-oriented table;
between stored samples it uses component-wise linear interpolation and marks
out-of-range files instead of extrapolating.

Explorer sources are session-only: adding, removing, or reloading them does not
dirty a FREDDY project and cannot emit a GHOST attachment. Changed or missing
source files are marked; **Reload selected** rereads them explicitly and keeps
the last valid cached data if a reload fails. The two loss tangents shown in
the tables are clearly labeled derived values and use `-imaginary/real`; no
other material properties are inferred. Density and conductivity are not in
the FREDDY material schema and therefore are not guessed by the explorer.
Curves above 5,000 stored rows use display-only extrema-preserving decimation;
the complete values remain available in the raw table.

## Material data tools

Open **File → Material Data Tools…**, or **Check, fit, or extract...** in
Material Explorer. Materials loaded in the explorer are listed there, the
selected ones first. Nothing is written until you save, and saved files are
added to the explorer. These tools need SciPy.

### Causality check

In a passive, causal material the loss determines how ε′ and μ′ vary with
frequency (the Kramers-Kronig relation). The check runs whenever you select a
material and reports the difference between the measured real part and the
closest one that the measured loss allows.

Measurements cover one band, but the relation needs the loss at every frequency.
FREDDY therefore treats the loss outside the band as unknown and picks the
non-negative amount that fits best. Between the rows it takes the loss as straight
lines. A failure means that no passive, causal material has these values, unless a
resonance lies between the rows. A pass is weaker evidence: a wrong thickness that only
scales ε still passes. The levels are:

| Result | Difference relative to \|ε\| or \|μ\| |
| --- | --- |
| Consistent | up to 2% rms and 6% at any compared row |
| Small mismatch | up to 5% rms and 15% at any compared row |
| Failure | above that |
| Cannot tell | above 5% rms, but the rows are too far apart to follow the curve |

At least five frequencies are needed. In files of more than 2,000 rows the loss of
every row counts, and the real part is compared at 2,000 evenly spread rows and at
the 200 rows that stand out most from their neighbors. A resonance narrower than
the frequency step also shows a mismatch, because its loss peak is not resolved.
Use a finer step when the check cannot tell.

### Debye and Lorentz fits

A fit describes ε and μ separately as a constant plus terms:

```text
ε(f) = ε∞ + Σ Δε / (1 + j f/fr) + Σ Δε f0² / (f0² − f² + j f w) − j σ/(2π f ε0)
```

Debye terms (relaxation frequency `fr`) describe broad relaxation. Lorentz terms
(resonance `f0`, full width `w`) describe resonances. All strengths, widths and
the optional conductivity are non-negative and ε∞ is at least 1, so every fit is
passive and causal. **Automatic** adds up to four terms until the relative rms
error reaches the target, and stops when more terms no longer help. That error is
relative to |ε| or |μ|, so in a low-loss material it says little about the loss.
The report therefore gives the error of the loss alone as well.

Use a fit to smooth noisy data, to fill gaps, or to describe a material with a few
numbers. **Save fit** writes the data frequencies or any start, stop and step. A
fit can be evaluated outside the measured band, but there it is only a guess, and
the save message says so. Terms whose frequency lies outside the data are marked
as poorly determined.

### ε and μ from S-parameters

Open a two-port Touchstone file (`.s2p`, or version 2 `.ts`), or a CSV with a
frequency column that names its unit and `s11_real,s11_imag,s21_real,s21_imag`.
`_db,_deg` and `_mag,_deg` pairs also work, and S12 and S22 are optional. Then
enter:

- the sample thickness, and the empty distance from each calibrated reference
  plane to the sample;
- the TE10 cutoff frequency for a rectangular waveguide, or none for free space
  or coax. The cutoff in GHz is 149.896 ÷ guide width in mm; WR-90 is 6.557;
- whether to extract **ε and μ** (Nicolson-Ross-Weir) or **ε only, with μ = 1**.

Nicolson-Ross-Weir loses accuracy near a half wave in a low-loss sample, where
S11 vanishes. For a nonmagnetic sample choose μ = 1, which fits S11 and S21
together and stays accurate there. The shaded range shows how far each value
moves for the assumed S-parameter error, and **Leave out rows above** drops rows
with a larger relative error from saved data. It does not include thickness
error: 1% in thickness changes ε·μ by about 2%.

A sample thicker than a half wave has several possible phase branches. FREDDY
picks the one whose phase delay and group delay agree best, and prefers branches
with μ near 1 and without gain. It says when another branch fits almost as well.
Enter the branch yourself in that case, or measure a thinner sample. With a
strong magnetic resonance in or near the band a wrong branch can win without
that note: compare two thicknesses. The frequency step must be fine enough that
the phase changes by less than 180° between rows.

Results use `e^(+jωt)`, like Touchstone files. FREDDY notes when the phase
through the sample rises with frequency. That is correct near a strong resonance,
for example in a magnetic absorber. In any other sample it means that the file
uses `e^(−iωt)` (select that option), that the phase changes by more than 180°
between rows, or that the thickness or distances are wrong.

FREDDY also notes rows that show gain, which a passive sample cannot have. Gain
above the assumed S-parameter error usually means a wrong phase branch,
thickness or time convention. Smaller gain is normal noise in a low-loss sample;
saving sets it to zero loss and reports how many values and how large they were.

S12 and S22 columns that hold only zeros (nothing above −120 dB), as in a one-way
measurement, are left out of the average. A note says so, and another appears when
S12 and S21, or S11 and S22, differ by more than 0.05.

## Portable project files

FREDDY JSON projects store layer materials, Material Mix files, and output
locations relative to the project JSON when they are in its directory tree or
one neighboring directory. Moving that folder structure to another machine
therefore keeps those links intact. More distant or cross-volume absolute paths
remain absolute, are listed in the JSON's `path_portability` metadata, and
produce a warning when loaded because the external file must be copied or
reselected separately. Project and nominal solver-facing CSV writes are
same-directory atomic, so a failed write does not truncate an existing file.

A damaged project is refused with the entry at fault, and the open study stays as
it is: an unknown name, a missing layer or recipe entry, `"false"` in place of
`false`, or another word than the choices. A missing setting gets its default.

## Material CSV format

Material inputs and mixed-material exports use exactly five comma-separated
columns with a required header:

```csv
frequency_hz,eps_real,eps_imag,mu_real,mu_imag
1000000000,3.2,-0.15,1.0,0.0
```

Use a `.csv` extension. Both tools accept UTF-8 with or without a BOM, blank
lines, and full-line `#` comments. Column order, capitalization, spaces,
parentheses and brackets may vary; for example `Frequency (GHz),EPS REAL,EPS IMAG,MU REAL,MU IMAG`
is accepted. Each required physical quantity must occur exactly once, and the
frequency header must specify Hz, kHz, MHz or GHz. Space/tab-separated and headerless
files are rejected. See the [shared file format](../GHOST/MATERIAL_CSV_FORMAT.md).

Exports use Hz; input frequency units are converted explicitly. FREDDY and GHOST
use the `e^(+j omega t)` convention, so a passive lossy material has negative
imaginary permittivity and permeability. Positive imaginary values beyond rounding
are rejected as active/gain media; use **Flip sign** in the File Converter for
data that list loss as positive. Frequencies must be positive and unique;
interpolation is linear in the real and imaginary property components and
extrapolation is not performed.

## Impedance CSV format

Nominal impedance exports use the following canonical header, comma separator,
Hz frequency and impedance in ohms. GHOST also accepts equivalent presentation,
column order and explicitly declared frequency units as described above:

```csv
frequency_hz,resistance_ohm,reactance_ohm
1000000000,120,15
```

**Added frequency rows.** GHOST interpolates resistance and reactance linearly
between rows. Near a coating resonance (roughly a quarter wave thick) the
impedance swings through thousands of ohms between two rows, and the straight line
between them represents a different surface: a low-loss 0.25 in coating sampled
every 0.5 GHz can be off by more than 1 in reflection coefficient. By default,
PEC-backed Impedance and IBC Batch exports therefore add rows where the
interpolated normal-incidence reflection coefficient would differ from the stack
by more than 0.01. The requested rows are always kept, smooth absorbers usually
gain no rows, and **Run details** states how many rows were added and, in
Impedance, the largest error found before and after. Clear **Advanced → Add
frequency rows near resonances** to export only the requested rows. The check
covers the rows of the material files and follows the wave through the stack, so a
coarse step does not hide what lies inside it. At a lossless resonance the
impedance is infinite; the row there holds 3.77 MΩ, which reflects within 0.0002
of it. An unresolved interval (an extremely sharp resonance or the limit of 20,000
added rows) is reported above the plot. Impedance plots, bandwidths and extremes
use the exported rows. Averages and tolerance bounds use the requested ones.

With **Tolerance cases** on, exporting also writes the envelope estimates to a
separate `_uncertainty.csv` analysis file so the nominal file remains directly
readable by GHOST. The seed envelope is the min/max over sampled tolerance cases:
the corners of the ±δ thickness/ε/μ box plus 9 evenly spaced points along each
scale axis across `[-δ, +δ]` (the other two scales nominal). From the most promising
of these and of points along the box diagonals, a search then moves all three scales
together toward the highest reflection at each frequency. Impedance exports and
plots additionally refine sampled axis extrema and susceptance zero crossings at
each frequency. This catches narrow impedance resonances between seed points;
resistance, reactance and reflection extrema are searched on both sides. If the
tolerance range includes an infinite impedance, no bounds exist: the nominal file
is still written and a message gives the reason. Refinement is capped at 1,024
additional evaluations per frequency; the report identifies incomplete searches.
One scale per axis applies to all layers together (fully correlated). The lowest
reflection and the resistance and reactance bounds are searched along the axes only,
and the search for the highest reflection can stop at a lower peak: these are
estimates, not certified worst-case bounds. Leading `#` lines in the sidecar state
the seed count, refinement work and limitations.

The same search raises the highest reflection wherever FREDDY judges tolerances:

- **Off Angle:** the bounds of every metric include the stack with the highest PEC
  reflection and the one with the highest air-backed reflection at each angle and
  frequency. A run with tolerances takes three to four times as long as the fixed
  cases alone.
- **Inverse Design:** the whole grid is ranked by the fixed cases. For the peak
  objectives (whole band and per-layer worst gap) the best designs are then searched in
  that order until no other can enter the list, at most 200 of them (**Run details** says
  when that limit was reached). The gaps of the listed candidates include the search.
  So do their worst curves and maps for every objective except yield. Mean and yield
  scores are not searched.
- **Material Mix:** the listed recipes are searched for the worst value of the chosen
  metric.
- **Verify candidates:** each level searches from its cases at every frequency and angle.
  The result is the highest reflection of all levels.

The search only reports values that a stack inside the tolerances reaches, so it never
overstates. In 4,800 random stacks (±10% thickness, ±5% ε and μ), compared with a grid of
2,025 cases and climbs from its highest, the fixed cases missed up to 1.6 dB, and more
than 0.3 dB in 2.6% of the stacks; the search missed at most 0.15 dB there, and 0.4 dB in
larger tests. Narrow resonances can hide far more: a stack that the fixed cases show at
−11 dB reaches −0.5 dB inside its tolerances. With more than eight per-layer tolerances
the fixed cases missed up to 4.6 dB in thick stacks and the search up to 1.6 dB.

Free-space (air) backed exports are planar analysis results, not one-sided
IBCs. They are written with a leading `#` note and the distinct header
`frequency_hz,free_space_backed_resistance_ohm,free_space_backed_reactance_ohm`,
which GHOST's IBC loader refuses; PEC-backed output keeps the header above.

Phase uncertainty
bounds are unwrapped about the nominal phase and can therefore lie outside
`[-180, 180]`; this avoids false 360-degree spans at the phase branch cut.

## Exhaustive individual and combined thickness studies

**Thickness → Setup** is the single home for thickness sweeps and tolerance
analysis. Check **Vary** on each selected bulk layer and enter **Minimum,
Maximum, and Step**, in inches. Ranges are shared with Inverse Design and can
also be changed in the layer editor. Unchecked layers stay nominal. Set the
frequency and incidence-angle sweeps, polarization, and PEC reflection target.
Angles are measured from the surface normal.

Every minimum + k × step value not exceeding maximum is evaluated. An off-step
maximum is excluded: 0.090–0.110 in with step 0.006 gives 0.090, 0.096, 0.102,
and 0.108 in. The table shows the count and actual last value. Equal limits
define one value. Three layers with 3, 4, and 5 values give 60 joint stacks.
The calculation covers every layer individually (others nominal), plus every
joint combination, reusing shared evaluations. Material properties, sheet
resistances, and layer order stay nominal. Manufacturing distributions do not
restrict this grid. Nominal is a separate reference and is included in bounds
only when it belongs to the defined grid; it can lie outside the bounds.

Results include:

- **Thickness envelopes:** pointwise minimum/maximum PEC reflection versus
  frequency. More negative means less reflection. Choose a polarization and
  one angle, or pool all selected angles. Click a point to inspect the actual
  thickness combinations producing its bounds.
- **Whole-band best/worst stacks:** realizable stacks ranked by their largest
  reflection across all selected frequencies, angles, and polarizations. The
  best minimizes that peak; the worst maximizes it. The plot displays those
  fixed stacks at the chosen angle/polarization, or their worst-angle curves.
  An envelope can use a different stack at every point; these curves cannot.
- **Layer sensitivity:** largest whole-band margin loss from varying each
  layer individually relative to nominal. This is not a variance decomposition.
- **Layer details:** the existing single-layer heatmap, frequency curves,
  phase, power balance, bandwidth and slice tools, using captured results at
  the chosen angle. Other layers remain nominal.

A passing grid case meets the limit at every selected operating point. Counts
are not manufacturing yield. Requirement comparisons allow 1e-10 dB for
floating-point roundoff; the calculated reflection values remain unchanged.
Every discrete grid case is evaluated, but extrema between thickness,
frequency, or angle steps are not certified. Refine the steps to check narrow
resonances. Preflight reports the work and rejects more than 250,000 joint
combinations, 50 million response points, or excessive retained array storage;
it never silently samples or skips cases. Individual metric grids are retained
for the detailed viewer, while joint responses are reduced as they are computed.

**Export envelope CSV** includes every panel, polarization, angle, and frequency,
with the actual thickness combinations attaining its lower and upper bounds.
When both polarizations were analyzed, it writes separate `<name>_TE.csv` and
`<name>_TM.csv` files. Each contains only its named polarization, including all
individual/combined panels and bound witnesses. A single-polarization run keeps
the chosen filename. JSON remains one complete report containing both.
**Export study JSON** includes captured settings, layers, individual metrics,
case indices, bounds, best/worst stacks, method version and a fingerprint of
the material values actually loaded. Ties use the lowest captured case index.
Editing inputs does not relabel results. Cancellation or error keeps the previous
completed study. Projects save inputs, and loading a project clears results.

## Inverse manufacturing model

Inverse Design shows its frequency, incidence-angle, objective and tolerance
settings directly. The combination count updates as inputs change and shows
the total response points to evaluate. **Advanced → Keep best** controls
storage only; every defined design is still evaluated. Layer Edit, Thickness
and inverse layer selection share the same **Vary / Minimum / Maximum / Step**
controls. Unchecked Vary means Fixed; inactive range fields are ignored.

IBC Batch's **Use current layer range** copies the selected layer's range in
the chosen inch/mm units.

Results offer upper/lower bounds only when those bounds were captured for the
selected metric and polarization. Tolerance span/envelope requires both bounds;
nominal-only results do not imply zero uncertainty. The editable **Comparison
limit** affects display comparisons, not a captured inverse ranking or study.

The separate distribution-based inverse objectives and candidate verification
remain available under **Inverse Design → Edit per-layer tolerance bounds**.
They support thickness, sheet resistance, and signed ε/μ component bounds,
uniform or truncated-normal distributions, and shared Gaussian factors.
These assumptions estimate modeled yield; they do not change the exhaustive
Thickness grid.

## Thickness-batch IBC export

Use **IBC Batch** to write one nominal solver-compatible IBC CSV for each
requested thickness of one material layer. Choose the layer, thickness
start/stop/step, and `in` or `mm`; the default 0.015-to-0.030 inch sweep
uses a 0.001 inch step and writes `ibc_0p015in.csv` through `ibc_0p03in.csv`.
Saved projects retain inches or millimeters. The Impedance frequency sweep is shared
with this mode. Every batch output is broadside and PEC-backed, and all other
layers, material tables, and stack ordering remain unchanged.

Each file can contain extra frequency rows near its own resonances (see
[Impedance CSV format](#impedance-csv-format)); the Results plots compare every
file on the requested frequencies. Added rows count toward the 1,000,000-row
batch limit.

The page shows the exact file count and endpoint names before the run. Existing destinations require one confirmation for the complete set.
FREDDY computes and stages the complete set before publishing it, and restores
prior files if publication fails, so a partial batch is not left behind. A
multi-file batch is deliberately not auto-selected for GHOST; attach the CSV
for the desired thickness explicitly.

IBC Batch now opens **Results** after export. Compare reflection curves,
frequency/thickness maps, passing bandwidth, coverage, resistance/reactance,
and the sampled frequency of minimum reflection. The optional table links each
thickness to its output file. **Use selected IBC for GHOST** verifies the chosen
file against the exported result before enabling the existing GHOST handoff.
Results are published only for a completed batch; changed output files cannot
silently replace the data shown in its plots.

## Analysis results workspaces

**Impedance, IBC Batch, Thickness, and Off Angle** have separate Setup/Results
tabs, large plots, optional comparison tables, and run-context image exports.
Each mode retains its own last successful run. Editing setup does not relabel
the cached results; loading a project clears the session's result caches.

Off Angle and Thickness **Layer details** add reflection threshold contours, multiple
frequency overlays, passing bandwidth and coverage, and selected-frequency slices.
Off Angle also shows tolerance envelopes and the worst case. Thickness varies only
thicknesses, with nominal materials, and tracks the sampled null location.
Bandwidth interpolates frequency samples without extrapolation, and passing
samples do not guarantee untested intermediate conditions.

Hovering a sweep, TE/TM, coating-error, inverse angle, or sensitivity failure
map shows `(x, y, z)` in the plot toolbar, where z is the sampled value of the
cell under the cursor. Clicking a sweep map snaps **Selected** and **Slice GHz** to
the nearest computed samples, marks them with dashed crosshairs, and the toolbar
keeps reporting that `Selected (x, y, z)` point beside the hover readout.

Maps have a **Color scale** row that is automatic by default. Clearing **Auto**
fixes the displayed range. Enter round **Min**/**Max** values: later runs keep
the scale, so maps of two stacks match in a presentation. Each metric and its
tolerance span keep separate limits, so a dB scale is never applied to phase.
Fixed scales are saved with the project; a project saved without one keeps the
current session's scales. Colorbar arrows mark values clipped to fixed limits.
The inverse angle map has the same row. The Material Mix performance map uses
the **Auto color scale**, **Min** and **Max** fields above it; press Enter in
Min or Max to apply typed limits.

Off Angle uses one **Polarization: TE / TM / Both** selector. Both computes two
responses and exports `<name>_TE.csv` and `<name>_TM.csv`, with the same metric
columns and full sample grids. Results compare them on a shared map scale.
Comparison CSV exports also include every captured polarization in separate
named files, regardless of which polarization is displayed. Existing destinations
are checked before writing. Unsupported oblique TM for directional materials is
rejected explicitly. Oblique TE is supported for nonmagnetic directional
materials; magnetic ones are rejected (see Numerical scope).
Broadside scalar IBC exports remain solver-compatible three-column files: those
workflows compute one normal-incidence impedance, not two oblique polarizations.

Impedance displays resistance/reactance, reflection, tolerance bounds, and
nominal reflected/absorbed/transmitted power for its selected backing. The
GHOST coating check supplies TE/TM approximation-error charts and maps, with
the original report under Run details. It remains a planar scalar-IBC check,
not finite-body RCS certification.

See [Workflow shortcuts](../../GRIM_Backend/docs/README.md) for view definitions and the
file-selection workflow. Frequency overlays above 5,000 points retain extrema
while reducing display points only; exported values and band metrics are intact.

## Inverse design: analyze all combinations

**Layer ranges…** defines fixed values or finite minimum/maximum/step
ranges. **Analyze all combinations** evaluates their complete Cartesian product
in a stable order. The setup displays the exact combination count and the
response points to evaluate. Values
start at Minimum and advance by Step without exceeding Maximum; an off-step
Maximum is excluded. A varying range needs an explicit step.

The design grid is always exhaustive. Joint tolerance sample counts and seeds
control the uncertainty analysis, not how many designs are searched. Legacy
design-search budget/refinement settings remain ignored. **Keep best** limits displayed candidates only, not evaluations. **Stop and keep
best** retains complete scores and marks an interrupted analysis incomplete.
**Resume remaining** finishes the same grid without rescoring completed designs,
or finishes interrupted plots. It is disabled once the run is complete. Inputs
and material contents must still match. For recovery after closing the
application, choose an optional **Advanced → Recovery file** before starting. Completed
scores are saved about every 30 seconds at combination boundaries and when
scoring stops or completes. **Choose…** can also save an idle search.
Reopen the matching saved project, choose **Load…**, then
**Resume remaining**. Clearing the recovery field disables disk saves.
Starting a fresh analysis with an existing recovery path selects a new
`-fresh-...fsearch` file automatically and leaves the existing file intact.
The Recovery file field shows the new destination. A loaded checkpoint can be
copied with **Choose…** before Resume rebuilds its plots.
Recovery archives contain scores and identity checks, not a project or material
copies; changed code, changed inputs, and corrupted scores are rejected. Plots
are rebuilt after loading without rescoring completed combinations. Recovery
files are limited to 512 MiB of scores; larger grids can still run with the
optional recovery field cleared.
Saved candidates receive separate project and output destinations. See the
[workflow guide](../../GRIM_Backend/docs/README.md) for examples. Material Mix retains its
separate recipe-search behavior.

Inverse Design now separates **Setup** and **Results**. Results opens after a
run and provides a full-width plot with five views: reflection overlays,
null depth versus passing bandwidth, analysis history, and the angle map and
tolerance envelope of the selected candidate. The
candidate table can be shown for sorting and choosing overlays, or hidden for
more plot height. The selected candidate can be applied or saved from Results;
sorting does not change its identity. The plot toolbar exports the current view.

An adjustable reflection target (initially −10 dB) supports comparison of deep
narrow nulls against broader responses. The default curve is the pointwise
worst analyzed angle/tolerance case; analyzed-point percentiles remain available.
Band coverage and the widest contiguous passing interval are estimated by
linear interpolation in dB on the sampled sweep, without extrapolation.
Discrete targets report point coverage only, with no inferred bandwidth.
These are display metrics for retained candidates; the search continues to
rank its captured objective. Increase **Keep best** to review more
alternatives and use a finer frequency sweep to verify narrow features.

Analysis history shows every completed combination and the running best score at the
fixed tolerance cases, including work preserved by Resume. A complete run finds the
best selected objective on the specified finite grid, not between grid values or
under untested conditions. A partial run is explicitly incomplete.

New workspaces default to **Whole-band PEC reflection requirement (worst point)**.
For a requirement over the full requested region, select this Score and enter **Reflection Target
(dB)**. The objective minimizes `max(reflection_dB) − target_dB` across every
requested frequency, incidence angle, and nominal/tolerance case. Lower is
better; **Gap ≤ 0 passes**, and **Req. margin = −Gap**. A flat −11 dB design
therefore beats a −40/−1 dB narrow-null design against a −10 dB limit, even though
the narrow-null design has a better mean. The original mean objectives remain
available; existing projects preserve their saved objective.

Choose **Both** to rank each design against TE and TM together. Whole-band and
worst-gap objectives take the worst of all requested polarizations; legacy mean
objectives average both. Comparison curves/maps use the worse polarization at
each angle/case, including their nominal curves and point percentiles.

Two **Per-layer tolerances** objectives use the bounds entered through **Inverse Design → Edit per-layer tolerance bounds** directly during exhaustive inverse ranking. Selecting either automatically disables shared stack variation, since these are alternative uncertainty models.

- **Worst sampled reflection gap** checks nominal, individual parameter ends,
  all box corners for up to eight parameters (the two all-low/all-high corners
  otherwise), and joint Sobol interior samples. It minimizes the worst sampled
  reflection minus the limit, then searches the best designs from the highest of these.
  These rectangular support probes ignore group and distribution restrictions; they are
  conservative scenarios, not certified bounds.
- **Modeled failure fraction (%)** minimizes the percentage of statistical
  trials missing the limit at any sampled frequency, angle or polarization.
  It uses the entered bounded distributions and groups. All designs share the
  same normalized trials for a fair comparison. Nominal is shown separately
  and does not enter the failure percentage. A zero score is not a guarantee.

Bounds, distributions, groups, sample count and seed are captured in search
identity; changes invalidate resume. Percentage bounds follow each candidate's
nominal thickness/resistance. Absolute bounds must remain physically valid at
the minimum allowed design value. New numerical implementation versions also
invalidate older checkpoints; saved projects remain loadable.

Use **Results → Verify candidates…** to check the selected candidate or all
retained candidates independently. Set verification samples/seed, independent
yield repeats and frequency/angle refinements in that dialog; only applicable
settings are shown. Ranking shows samples/seed only for manufacturing objectives.
Unused sampling inputs do not block a nominal search. Verification bisects every frequency/angle
interval at each configured level and doubles joint interior tolerance samples,
while retaining previous samples, nominal and boundary probes. Discrete targets
remain discrete in frequency; angle intervals are still refined. It uses either
per-layer bounds or shared systematic scales and refuses ambiguous simultaneous
models. For per-layer bounds it also estimates yield using fresh independent
scrambles on the finest grid. Verification seeds differ from the ranking seed.
A run is limited to 50 million response points, counted from the exact cases,
frequencies and angles at each level.

The comparison table sorts by verified worst margin or modeled yield. It shows
the final refinement change, repeat range and sampling standard error. A
"sampled stable" result requires two successive changes of at most 0.05 dB;
this is evidence of numerical stability, never a continuous guarantee. The
details identify the worst frequency, angle and polarization, and the tolerances there.
**Export verification JSON** saves the designs, bounds, seeds, refinement history,
worst condition and provenance. Stop discards incomplete verification and keeps
the previous captured report. Settings persist in projects; verification results
are exported separately. Verification compares retained candidates only and
does not claim to find an optimum among discarded designs.

The captured search requirement appears in Results. Its gap and margin remain
fixed when the display target or percentile changes. Discrete targets apply the
limit at each requested point, without claiming an intervening band. Refine the
frequency/angle grid to verify between samples. Search recovery and candidate
application/save validate the objective, active limit, and constant properties;
changed inputs require a fresh search. Recovery files from older solver code
are rejected by the existing implementation fingerprint check; saved projects
remain loadable.

The selected candidate also has an angle/frequency map and a tolerance envelope
at a selected angle. The run retains explicit angle/tolerance labels for these
views; later setup changes cannot change their interpretation.

Combinations are generated by index without allocating all proposals. Five
scores per evaluated design are retained in a compact numeric array; full
response curves are computed only for the retained candidates. Material and
wave-term preparation is reused across the grid. Mean and whole-band objectives
are evaluated in blocks of designs that share their lower layers; Stop, Resume
and recovery saves act between blocks. Equal scores retain stable
grid order, making identical runs reproducible without a random seed.

## Numerical scope

- Incidence angle is measured from the surface normal and must satisfy
  `0 <= angle < 90 degrees`.
- Use TE/TM labels. HH=TE and VV=TM are retained only as legacy aliases for a
  vertical plane of incidence.
- Directional materials are supported only on their measured 0- or 90-degree
  principal axes. Arbitrary tensor rotation and cross-polarization require a
  full anisotropic field solver.
- The two-axis files do not measure out-of-plane properties. Directional layers
  therefore support oblique incidence only for TE, and only when both files have
  permeability within 0.02 of 1 at the requested frequencies. Normal incidence
  is unrestricted. A permeability tolerance scales every direction of such a
  layer alike, including the out-of-plane one that was not measured.
- Lossless layers of negative ε and negative μ can cancel each other's decay.
  FREDDY refuses the rare stacks in which so little is left that rounding would
  decide the result. A realistic loss avoids this.
- Air-backed impedance is a planar analysis result, not generally a valid
  one-sided boundary condition for a closed transmitting body.
- Effective-medium rules are morphology-dependent approximations. The guide
  lists their assumptions. They do not replace measured mixture properties.
- Wiener series describes laminae with the electric field normal to them. It
  uses the harmonic mean for permittivity and the arithmetic mean for
  permeability, because the magnetic field then lies in the laminae.

## Material Mix workflows

The Material Mix tab supports three related jobs:

- Predict effective frequency-dependent ε and μ from a known volume recipe.
- Search bounded volume fractions for a target ε/μ curve or constant.
- Search bounded volume fractions and a specified layer thickness for a
  reflection, absorption, or transmission requirement across a frequency and
  incidence-angle grid.

### Particle shape

Each material in a recipe can be **Spheres or irregular grains** (the default),
**Flakes**, or **Fibers**, set in its component dialog. Shape matters most for
high-contrast fillers: a thin iron flake raises permeability far more than the
same volume of iron spheres, because the demagnetizing field along its face is
small. Particles are modeled as spheroids.

- **Aspect ratio** is the long dimension divided by the short one: diameter ÷
  thickness for a flake, length ÷ diameter for a fiber.
- **Random** orientation gives an isotropic material and works with Bruggeman
  and Maxwell-Garnett.
- **In the layer plane** describes flakes or fibers that lie flat, with fibers
  at random azimuth. It needs Maxwell-Garnett. The layer is then directional and
  FREDDY computes only its in-plane properties, so performance targets are
  limited to normal incidence. **Add selected as layer** adds a directional layer,
  for which other angles are limited as under Numerical scope. An exported CSV does
  not record this limit; GRIM asks before attaching it to GHOST.
- The Maxwell-Garnett host (material 1) is continuous, so its shape is unused.
  Looyenga, Lichtenecker and the Wiener rules have no particles and ignore it.

Enter the particles' own ε and μ. Data measured on a filled composite already
include shape and loading. The model does not add eddy currents or resonance
inside a particle, so conducting particles must be thinner than about a skin
depth, and every dimension must be small against the wavelength in the mixture.
Long conducting fibers often break the second condition. Randomly oriented
flakes start to overlap near a volume fraction of 1.5 ÷ aspect ratio, and fibers
near 1.5 ÷ aspect ratio squared. A line under the recipe reports when a recipe is above that
level, where contacts and clusters make any mixing rule qualitative.

### Search and export

Recipe samples are evaluated as they are generated; at most 100 candidates are
retained for comparison. Fixed bounds defining one recipe evaluate it once.
With two ingredients the samples cover the whole allowed range in fixed steps, finer
toward both ends, so the seed makes no difference. With more they are random: a
quarter of them have small shares, down to 0.01%, and a quarter lie close to the best
so far. Refinement starts from recipes that differ and adds up to 300
evaluations per retained candidate. **Stop search** cancels sampling, refinement,
or result preparation without publishing an incomplete result. Changing inputs
while a search runs invalidates its eventual result. A blank **Seed** draws a
random seed for that run; the status line reports the seed actually used,
so entering it reproduces the search.

**Export selected CSV** and **Add selected as layer** use the properties,
frequency grid, and thickness captured in the displayed result. They do not
recalculate from material files that may have changed on disk. Recalculate
explicitly to analyze updated material data.

Performance targets can use PEC or air backing and TE or TM polarization. A
candidate's requirement gap is evaluated at every requested frequency/angle
point: for an upper limit the gap is `max(value) - target`, and for a lower
limit it is `target - min(value)`. A gap at or below zero passes. When material
or thickness uncertainty is enabled, the results separately report the worst
gap inside the tolerances (box corners, per-axis samples and the search described
under the impedance uncertainty report); this is the pass/fail value even if
average-case scoring was selected for ranking.

The predicted or optimized effective properties still depend on the selected
mixing law and its morphology assumptions. Performance optimization does not
remove that limitation; validate a promising recipe with measured mixture
data before treating the result as a manufactured-material specification.

## Tests

From `tools/FREDDY`, run `python -m unittest discover -s tests -v`. The suite
checks the solver against an independent field-matching solution, the mixing
rules against exact laminates and bounds, Inverse Design and the thickness and tolerance
studies against stack-by-stack answers, exported impedance files through GHOST's
own reader, and the material data tools against known materials.
