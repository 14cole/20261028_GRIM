REVIEW  
Area: PPT, round 2, part C  
For: PPT tab session, session_01YC27C1qqFzfQfMrMZYAsyS  
Commit reviewed: 86a884201a89e25cbbef3b55376a9099884b41f6  
Computer: Debian 13 x86-64, Python 3.12.14, PySide6 6.11.1 offscreen, Matplotlib 3.11.2 with font fallback. **No Windows PowerPoint. All Office automation simulated.**  

Findings: P38–P40. [Scripts](https://github.com/14cole/20261028_GRIM/tree/review/ppt-codex/round_2). The statistical arithmetic agreed for the cases below. Two exported labels can still mislead a reader.

### P38. The first and seventh default overlays use identical legend keys.

**Harm** — A reader cannot assign the higher return to the correct dataset using even the full-color key.  
**Steps** — `identity.py`. Check seven datasets A through G with constant 0 through 6 dBsm respectively, one VV cut. Keep default line styles and the header legend. Export images.  
**Came out / should come out** — Both A and G show solid #1f5f99. In the 643 × 460 plot a vertical scan hits that solid blue at rows 151–153 and 269–271. Two solid blue keys occur on the same legend row. Expect distinct identifiers or a warning.  
**File and line** — report.py 694–701, 807–816, 1035–1044. The six-color cycle repeats without changing dash pattern.  
**New since a3a89518 or older** — Older.  
**How I tried to refute it** — Fresh processes, checked plan styles, actual PNG and header, then removed G and saw one blue trace and one blue key. Direct renderer `readability.py` reproduces it.  
**How sure** — High. A manual style change is available.

### P39. A band percentile title can imply a constant sample count while the calculation uses different counts.

**Harm** — A reviewer cannot reproduce the percentile rank or spot a loss of coverage from the panel.  
**Steps** — `identity.py`. At 0,10,20,30,40° use powers [0,1,4,100,missing] at 8 GHz and [0,1,4,100,1000] at 9 GHz. Frequency sweep, 0–40°, nearest-rank P75.  
**Came out / should come out** — Title “5 common samples”, no invalid-sample note. The **correct** values are 6.0206 and 20 dBsm. Ceil(0.75 N) selects the third of four and fourth of five, respectively. Expect “5 common directions, 4–5 valid per cut” or an exclusion notice.  
**File and line** — plot_data.py 1347–1364, 1379–1385.  
**New since a3a89518 or older** — Older.  
**How I tried to refute it** — Fresh GUI and direct builds. Complete the fifth value and rank moves to four. Checked NumPy inverted CDF and the sorted lists. The corresponding exceedance and sector panels explicitly disclose invalid samples.  
**How sure** — High on displayed wording, medium on classification given the guide's common-coordinate definition.

### C1. Microsoft contracts

**P40. The P19 warning can miss title overflow when the text starts inside the frame.**

- Harm — the exported slide can extend past its title box without the warning the owner chose. This concerns detection alone.
- Steps — `python round_2/office/offset.py grim`. Simulated PowerPoint, actual named-layout preflight and write. Choose a template with a top-anchored title, 40 pt high, 10 pt top margin. Export a wrapped title measuring 36 pt high at the 8 pt floor.
- Came out / should come out — no warning. The bottom is 2 + 10 + 36 = 48 pt, while the shape ends at 2 + 40 = 42. Equivalently only 30 pt remains below the margin for 36 pt of text. Expected a warning. See Microsoft Learn [BoundTop, Example](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.textrange.boundtop), [BoundHeight, description](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.textrange.boundheight) and [MarginTop, description](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.textframe.margintop).
- File and line — report.py 1600–1608, 1620–1632, 1727–1728.
- New since a3a89518 or older — older omission. Baseline never warned. The new warning catches oversized text but misses these offsets.
- How I tried to refute it — two fresh runs. Same 6 pt overflow with a 46 pt high box of text and zero margin does warn. 36 pt and zero margin is quiet. Horizontal analogue gives the same distinction.
- How sure — high for the geometry test, medium overall. The stand-in supplies rectangles, not measured Windows typography.

Checked and right — [Call-by-call source matrix](https://github.com/14cole/20261028_GRIM/blob/review/ppt-codex/round_2/office/contracts.md) maps the calls and constants to Microsoft Learn, including 92 VBA member and enum pages. Slide sizes, font sizes and placement use points. Embedding flags and format 24 agree. Crop is measured against original dimensions. The bridge avoids application-wide Quit. [Microsoft's CreateObject table](https://learn.microsoft.com/en-us/office/troubleshoot/office-suite-issues/getobject-createobject-behavior) lists PowerPoint as MultiUse only through 2007. No claim about a private 365 instance. [Presentation.Close, Remarks](https://learn.microsoft.com/en-us/office/vba/api/powerpoint.presentation.close) says no save prompt, so working on a separate copy matters.

Not checked — native COM binding and lifetime, actual ownership on modern Windows, UI scaling, current PowerPoint typography, busy-server behavior and click order. ShapeRange documents membership without promising click chronology.

### C2. What would it take to reproduce a statistic?

- [IEEE 1502-2020, public description](https://standards.ieee.org/standard/1502-2020.html) addresses measurement, calibration and range testing. I could not verify any normative rule there for angular weighting, quantiles or bin edges.
- The [Naval Air Warfare Center Electronic Warfare and Radar Systems Engineering Handbook, §4-4 p. 4-4.2, eqs. 6–7](https://www.microwaves101.com/uploads/EW-Radar-Handbook.pdf#page=105) gives received power proportional to linear σ with the remaining terms fixed. [§4-11 p. 4-11.3, Figure 5 and surrounding text](https://www.microwaves101.com/uploads/EW-Radar-Handbook.pdf#page=136) describes the azimuth cut, frequency, polarization and 10 log₁₀ σ relative to 1 m². Linearity supports the arithmetic mean in power, conditional on the chosen population. It does not imply uniform weighting over angles. [MIT Lincoln Laboratory, Target Radar Cross Section, slide 4](https://www.ll.mit.edu/sites/default/files/outreach/doc/2018-07/lecture%204.pdf) defines the equivalent area by received power. [Radartutorial, Radar Cross Section, Fig. 1 and text preceding the contents](https://www.radartutorial.eu/01.basics/en/rb56.en.html) illustrates aspect dependence. [MathWorks, Modeling Target Radar Cross Section, fluctuating target discussion after the Swerling density equations](https://www.mathworks.com/help/radar/ug/modeling-target-radar-cross-section.html) uses mean linear cross section. Its temporal ensemble is different from a deterministic aspect sweep.
- `practice.py` used four valid m² values [0,1,4,100] and a missing fifth. Mean 26.25 → 14.1913 dBsm. Median 2.5 → 3.9794 dBsm. Maximum 100 → 20 dBsm. Power averaging answers a received-power question at fixed geometry and normalization. Averaging decibels would correspond to a geometric mean of positive powers and fails at zero. See [Python statistics.mean and median, even N](https://docs.python.org/3/library/statistics.html#statistics.median). A nearest-rank P50 is not in general the even-sample median.
- Nearest P75 gives 4 m². Interpolated P75 gives 28 m². [NumPy percentile, method](https://numpy.org/doc/stable/reference/generated/numpy.percentile.html) calls these inverted_cdf and linear. [NIST/SEMATECH §7.2.6.2, alternative methods R6–R8](https://www.itl.nist.gov/div898/handbook/prc/section2/prc262.htm) shows why “interpolated” alone is insufficient. GRIM matches R7, index 1+p(N−1) on ordered linear powers for fraction p. All 32 rank boundary checks matched integer arithmetic with a minimum rank of one. A 0.05 shift failed.
- At or above means 100 minus the percent strictly below. On [0,1,1,100], at 1 and 100 m² the results are 75 and 25%. [SciPy percentileofscore, strict](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.percentileofscore.html) agreed. Zero contributes to N. For sectors see [NumPy histogram, Notes](https://numpy.org/doc/stable/reference/generated/numpy.histogram.html), half-open except last, and P37 for the difference from closed Plotting boxes. Edge tolerance and periodic duplicates are additional GRIM rules. A reader still needs the valid population per cut, equal-look weighting, seam/max handling and edge origin. P29 shows why equal look count and equal angle can diverge.

### C3. Room and print checks

- [Microsoft Support, Tips for creating an effective presentation, font size row](https://support.microsoft.com/en-us/office/tips-for-creating-and-delivering-an-effective-presentation-f43156b0-20d2-4c51-8345-0c337cefb88b) recommends avoiding text below 18 pt, larger in big rooms. GRIM uses 6 pt notes, 7.5 pt small ticks and an 8.5 pt ordinary master key. On a 540 pt slide at 1080p a 6 pt em is 12 px, subtending 6.37 arcminutes from six screen heights versus 19.10 at 18 pt. Actual letters occupy less. The six-panel layout warrants close reading.
- [WCAG 2.2 SC 1.4.3, ratios](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [1.4.11, graphical objects](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html) and [1.4.1, color alone](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html) are screening criteria here. `readability.py` found text/white 16.27:1 and six solid core/white ratios 6.66, 3.19, 4.53, 4.23, 4.99, 5.36. All clear the 4.5 text or 3 graphics benchmarks on white. White on white failed. This does not distinguish crossing lines.
- Luminance-matched neutral sRGB bytes were 92,144,118,123,111,107. Last two differ by only four. [Machado, Oliveira and Fernandes 2009, simulation matrices at maximum severity](https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html) via colorspacious 1.1.2 gave closest CIE76 distances of 3.50 for green/red under deuteranopia, 16.68 and 8.06 for blue/teal under protanopia and tritanopia. These distances help prioritize pairs for testing. They do not establish pass or fail.

**Not checked** — Full licensed IEEE clauses and independent access to standard RCS textbook chapters. I used the public scope, engineering handbook, teaching sources and library sections above. I did not infer a standard from a textbook citation in another work. No physical projector, reader study, gray printer proof or Office font substitution test.
