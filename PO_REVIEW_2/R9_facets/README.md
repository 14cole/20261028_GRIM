# R9 · Direct facet sensitivity on the complete example

**The layer trial moved 10/1,440 samples by more than 3 dB, all more than 40 dB below their own stock cut peak.** There is no independent coated vehicle reference in this experiment. The 10 changes cannot be counted as improvements or as errors.

The [R9 sphere trial](../R9/README.md) supplies the two 2.54 mm synthetic FREDDY layers. For each, apply one material to the whole supplied 3,664-triangle example. Keep the actual mesh, edge coefficients, shadowing and automatic bounce model from c7edff98. Only the direct illuminated facets use the layer's oblique plane-wave reflection in the trial. The edge correction's own call to the facet function is intentionally unchanged. Codex's harness runs outside the application. This sensitivity check does not test a full layer implementation or commercial absorber data.

Frequencies 1, 3, 5, 7 and 10 GHz in one call. Elevation 0°, azimuths 0–355° every 5°. Trial minus stock, depth from stock peak at fixed frequency and polarization. Among 360 samples in each row the dielectric changed one VV and one HH by over 3 dB. The magnetic changed two VV and six HH.

At 7 GHz, 90°/0° HH with the dielectric, stock −85.860 dBsm (94.701 down) became −74.229 (+11.631 dB). At the same angle and frequency with the magnetic sample in VV, −84.027 dBsm (84.565 down) became −75.548 (+8.479 dB). No calibrated absolute error is available.

Stock and trial took 7.19 and 6.37 s for dielectric, 4.89 and 4.95 s for magnetic in one shared-host run. Process high water rose from 245 to 260 MiB on the first pair and from 265 to 268 MiB on the second. This order does not isolate an incremental memory cost or support a speed claim.

[Levels](levels.csv) · [Depth](depth.csv) · [Dielectric cuts](dielectric.png) · [Magnetic cuts](magnetic.png)

Run `python PO_REVIEW_2/R9_facets/compare.py` or add `--report` for analysis only.
