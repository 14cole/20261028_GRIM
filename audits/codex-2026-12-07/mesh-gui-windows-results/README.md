# Specified-mesh Solver tab on Windows

Product commit `bc7e485717cacdf82d1b360e514d0f22538f8c21` passed 133 GHOST tests
in 22.2 s on Windows x64 with Python 3.11.9 and the release dependencies. The
validation loaded all three shipped 2D DLLs. The airfoil tests used inches,
18 GHz, P2, the Automatic backend, corner grading, and 180 monostatic angles
for both polarizations. Each test launched a separate headless GUI process.

| N per primitive | Minimum density | Outcome | Run click through export or refusal |
| ---: | --- | --- | ---: |
| 4 | Off | Published 1,416 panels, uncertified. The plot warned that the largest panel had electrical length 13.38, above the calibrated limit of 3. | 37.50 s |
| 2 | Off | Refused with “Mesh too coarse. Increase N and solve again.” and the original polynomial quadrature diagnostic. | 4.16 s |
| 4 | On | Refused. The first undersized primitive required at least N=35. | 0.27 s |

The full 180-angle complex fields on the published case matched Claude’s graded
single-mesh reference to 3.39e-14 (VV) and 3.25e-14 (HH), relative to each
channel's peak. The live result and exported fields were identical. The run
retained its override and density settings in both result and export metadata.
No test edited its input geometry. Timings are one run each on a shared
four-CPU runner.

[Windows validation run 47742052101](https://github.com/14cole/20261028_GRIM/actions/runs/47742052101)

`windows-47742052101.zip` is the original GitHub Actions artifact, ID
`16026013054`, SHA-256 `c04e256f56fe3b7f0c457e8e847bb0213692854caa78915ab00179481ba7b427`.
It contains each run's JSON record plus the published fields in NumPy format.
The harness and reference fields are in the adjacent `mesh-gui` folder.
