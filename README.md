# Independent GHOST investigations

**[Third review of UPD-264 and Fixed P3](third/README.md)** uses the submitted GHOST commit `0d8c82042370d2dd04815b8040811fb09d57171b`. The four studies cover fastener extraction, mesh certification, partial coatings and seam subtraction. For the measured exception on a 0.1 mm seam, see the [angle and depth plot](third/seams.png) and [the comparison of two drawings of the intact panel](third/fixed/README.md).

## Earlier checks at fa05ec33

The earlier experiments below use only GRIM commit `fa05ec33a64eaa92e19c48f14e9de294d378a9a5` and its requirements. The branch starts from an empty Git repository. It contains independent calculations, checks and experimental drivers only. The production checkout was left untouched. The [per-item reviews](https://github.com/14cole/20261028_GRIM/issues/81) record measured results and exclusions. The estimates below are empirical.

**Follow-up on the 512-panel switch.** [Common meshes for filled seams](paired/README.md) includes an executable prototype, two independent field calculations, a separate X-band sweep, both polarizations and complete pair timings. Matching alone still missed HH by 5.73 dB. With finer panels at both lips and checks on the difference, all 34 sampled pairs met 3 dB for the filled seam minus intact skin.

## What to try first

1. Compare related drawings on a common exterior mesh. A 0.5 mm notch took a case from 511 to 513 reference panels. Both whole results were within 0.00062 dB of the independent answers, yet subtracting the certified results missed by 17.12 dB at 15°. Keeping both reference meshes reduced the worst error within 30 dB of the difference peak to 0.76 dB. The slotted mesh grew from 91 to 537 panels.
2. Keep slanted material calculations experimental. The reduced-frequency assumption missed by 26.88 dB at the peak of an absorber difference. The coupled prototype improved one ring polarization while worsening the other.
3. Report an estimated depth separately for each channel and frequency. Certified cancellation errors can exceed 3 dB. The suggested warning caught every observed miss but also flagged many accurate points.
4. Check the input geometry when a weak level matters. A 16-sided coated cylinder was 21.02 dB above the intended circle near a cancellation. Against an independent calculation on those same sides the GHOST result was within 0.00259 dB across the four polygon resolutions.

## Reproduction

Use sibling directories grim, bench, home and venv. In their parent on Linux run

```sh
export HOME="$PWD/home" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
export PYTHONPATH="$PWD/grim/tools/GHOST:$PWD/grim" PATH="$PWD/venv/bin:$PATH"
cd bench
```

The original system used Python 3.12, a four-CPU quota and a 16 GiB cgroup. Performance observations are limited to the stated experiments. A stored field in one directory may use a different time sign, polarization basis or normalization from another. Use each local README before comparing complex numbers.

| Item | Evidence | Scope |
|---|---|---|
| [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203430516) | [Automatic and subtraction](plane/README.md), [round bodies](round/README.md), [groove error split](split/README.md), [coated examples](examples/README.md) | Threshold crossing, test condition, sharp edges, magnetic and dielectric checks. Selected cases only. |
| [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203637408) | [Weak fields](weak/README.md), [plot](weak/error.png) | 200 random PEC drawings and separately targeted disk cancellations. |
| [3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203170531) | [Slanted looks](oblique/README.md) | Local coupled solver, cylinders, slots and circumferential groove. |
| 4 | [Woo et al., 1993](https://doi.org/10.1109/74.210840) | No verified paper figures available. No measured validation claimed. |
| [5](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203367269) | [Model selection](layers/README.md) | Simple versus solid layers, including the FREDDY table and an open strip. |
| [6](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203696337) | [Targeted mutations](mutations/README.md), [survivors](mutations/survivors.csv) | 302 edits. Only the selected covering tests ran. |
| [7](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203782948) | [Random drawings](drawings/README.md) | 10,000 files emphasizing refusals, 115 valid solves. |
| [8](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203494770) | [Fixtures](fixtures/README.md), [sector derivation](groove/README.md) | Includes a test-helper singularity and [independent polygon check](split/README.md). |
| [9](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203061209) | [FMM sampling](sampling/README.md) | Conditional probability of missing specific damage, with a synthetic operator. |
| [10](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203723606) | [Large bodies](large/README.md) | Grazing HH, isolated metal strips to 500 wavelengths long. |
| [11](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8204128481) | [Frequency interpolation](sweep/README.md) | Complex cubic interpolation with midpoint checks. |
| [12](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203895232) | [Capacity](capacity/README.md) | Cylinder forecasts and measured sphere RSS. |
| [13](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203773551) | [Circular arcs](arcs/README.md) | Independent curved collocation versus straight-sided coated cylinders. |
| 14 | Windows | Unavailable on this Linux host. |
| [15](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8203795340) | [Saved-file workflow](chain/README.md) | Native fields, plotted traces, image and radar-frame assembly. |
