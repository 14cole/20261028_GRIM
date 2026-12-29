# Codex's review of Plotting and ISAR

On `main` 35467077, 2026-12-29: [Codex's report](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8196852887) and
[the Plotting session's answer](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8197213328), which repeats every finding and tests it with checks of its own:
13 confirmed, one denied (P2), one for the owner (P10). The orchestrator session comes to the same verdicts. Below is what it measured itself, with the scripts in [scripts/](scripts/).

| | Finding | Measured here | What happens |
|---|---|---|---|
| P1 | A mask that covers the whole image passes everything on | A target outside a scene of 0.6 m stays at -0.02 dB in **Include**. Fitted it would be at -81.33 dB, and at -53.45 dB with a scene of 0.4 m (`crop_mask.py`) | Corrected in [UPD-233](../../../reviews/UPD-233/README.md) |
| P3 | Az. vs D.R. reads too low when the frequency steps change | 8 to 10 GHz in 10 MHz and 10 to 12 GHz in 20 MHz: -0.12, -0.35 and -1.94 dB at 1.87, 2.81 and 3.56 m; summed directly -0.09, -0.02 and -0.02 dB. 2 to 6 GHz in 25 MHz and 6 to 18 GHz in 50 MHz: -4.03 dB at 1.42 m, summed directly -0.05 dB. The axis goes to 5.2 m where the steps support 3.75 m (`range_steps.py`) | Corrected in [UPD-233](../../../reviews/UPD-233/README.md) |
| P4, P5, P6 | Composite's closing look, Measure across gaps, Waterfall's mean at 0 and 360 degrees | Repeated with random sweeps: 32 of 85 images, 15 of 142 measurements and 1,917 of 9,002 means were wrong | Corrected in [UPD-233](../../../reviews/UPD-233/README.md) |
| P7 | The shown area is too wide in the corners | Found as well with random sweeps: in 67 of 1,485 with mixed and irregular steps the area is 15% or more too wide. A trial that takes the steps on both sides of a place together leaves 10 (`shown_area_sorted.py`, `limits_of_jitter.py`) | Corrected in [UPD-234](../../../reviews/UPD-234/README.md) |
| P8, P9, P11, P12 | "95% of points within", weighted P50, marker difference, average phase difference | Repeated later with random data: 2,019 of 3,000, 16 of 500, 12 of 100 and 1,453 of 3,000 wrong | Corrected in [UPD-234](../../../reviews/UPD-234/README.md) |
| P2 | A loaded mask is not mirrored by **Flip X** | Meant that way: the flips say how the file runs, not how the picture is drawn | A sentence in the guide, with UPD-234 |
| P13, P14 | A cut beside a much stronger neighbor; the loss between pixels | Limits | Sentences in the guide, with UPD-234 |
| P10 | Rounded coordinates are read as the even ones | Right guess 0.00 dB, wrong guess at most -1.30 dB (the session's numbers) | The correction stays. Whether GRIM says so with the result is for the owner to decide |
| P15 | A Waterfall mean over frequency can be about 40 times faster | Codex: 6.36 to 0.15 s for 7,200 by 2,000 samples; the session: 8.1 to 0.16 s | Approved by the owner on 2026-12-29; the Plotting session builds it |

`range_steps.py` runs only on versions before UPD-233; [`range_profiles.py`](../../../reviews/UPD-233/range_profiles.py) checks the same with random sweeps in every version.

Start: `OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore scripts/range_steps.py CHECKOUT`; the others the same way. `shown_area_sorted.py OLD.npz NEW.npz` reads two results of
[`shown_area_random.py`](../../../reviews/UPD-230/shown_area_random.py). The part of `crop_mask.py` for Composite does not run, because it lacks the samples that Composite keeps while it forms the image.
