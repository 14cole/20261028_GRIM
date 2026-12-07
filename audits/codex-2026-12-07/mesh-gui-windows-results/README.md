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

## Wavelength density from the Solver tab

Updated product commit `0eed502e2383c0de1a2f18d6e05bb17b32965e6e` passed all
134 tests on Windows x64 in 18.69 s. A headless Qt test selected Solve specified
mesh, P3, 10 panels per wavelength in the primary controls on the Solver tab.
Advanced stayed collapsed and the density floor stayed enabled. Global material
sizing, corner grading and the Automatic linear solver used their defaults.

The submitted geometry was the unchanged airfoil in inches. Both 2.0 GHz
and 2.1 GHz ran together, with 180 monostatic angles and both polarizations.
The reference was a fresh process running the same settings on an otherwise
identical airfoil file with literal `N=-10` on all segments. The two sweeps used
1,962 and 2,132 panels at the two frequencies, respectively. Every complex VV/HH
field was bit-identical between runs and between a run and its combined export.
The override and uncertified status were visible in the GUI and persisted through
the combined export and reopened recovery results. One whole sweep took 111.19 s
with the override and 109.97 s with geometry settings. The original 18 GHz
per-primitive publication case and both refusal controls also passed.

[Windows run 47748914003](https://github.com/14cole/20261028_GRIM/actions/runs/47748914003)
used all three shipped solver DLLs. `windows-47748914003.zip` contains the
original records and complex fields (GitHub artifact ID 16029322521, SHA-256
`177a3eec1b579fc138aa3e3ee1dd861eda112e0d2b91a4ebe37d4b4b9d41706f`).
