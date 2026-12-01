# A second independent boundary formulation on the oblique resonance

An existing Müller-type regional flux formulation solved the oblique body at the air-contour mode and at 0.1% detuning. The finest fields agree with Claude’s fixed P3 fields to **3.74e−6 of peak or better** in both polarizations across all 180 monostatic views. This supplies a cross-family check for the two rows in which multi.py’s guard refused. It also confirms the small empirical margin of the shipping Automatic 1e−3 result on this body.

I used the exact November 30 regional solver from the earlier frontier review, byte-identical SHA-256 `a787770d9caf93bfc65da8f5d2dd2e85d18b1b41ac9af3a274524850e1612056`. It has its own quadrature and signed integral operators, including the difference of material-weighted normal-derivative equations. It reads the ungraded eleven-segment oblique GEO emitted by Claude's original writer and builds its own graded meshes. Claude’s direct solver, placement rule, extinction rows and guard are absent from the numerical path. The fixed P3 comparison is the named native mesh with eight panels per local wavelength and twelve grading layers. All comparisons use complex amplitude and phase without registration, separately normalized to each reference channel’s own peak.

| Frequency | Equations, order and depth | Unknowns per channel | TE error | TM error | Fresh process wall / peak RSS |
|---|---|---:|---:|---:|---:|
| f* = 4.5784719005975205 GHz | flux, 5 / 4 | 1,050 | 9.35e−5 | 1.17e−4 | 2.8 s / 198 MiB |
| f* | direct value equations, 6 / 6 | 1,716 | **2.04e−2** | **1.88e−2** | 11.4 s / 414 MiB |
| f* | flux, 6 / 6 | 1,716 | 1.93e−5 | 1.34e−5 | 11.2 s / 414 MiB |
| f* | flux, 8 / 8 | 2,896 | 3.71e−6 | 1.32e−6 | 32.5 s / 984 MiB |
| f* × 1.001 | direct value equations, 6 / 6 | 1,716 | 9.22e−6 | 9.90e−6 | 11.4 s / 414 MiB |
| f* × 1.001 | flux, 6 / 6 | 1,716 | 1.94e−5 | 1.34e−5 | 11.5 s / 414 MiB |
| f* × 1.001 | flux, 8 / 8 | 2,896 | 3.73e−6 | 1.32e−6 | 56.1 s / 986 MiB |

The 6/6 direct and flux runs used identical mesh and collocation nodes. Changing only the equation removed the sharp exact-frequency error. The direct TE matrix’s estimated one-norm condition number rose from 6.73e5 off mode to 1.30e10 on mode. The flux values on the same mesh were 1.27e4 at both frequencies. The deterioration is in the boundary integral representation. The physical scattering field varies smoothly over this frequency perturbation.

Against the finest independent flux fields, shipping Automatic’s two TE discrepancies are **9.745e−4** at f* and **9.783e−4** at f*×1.001. The TM values are 6.287e−4 and 6.243e−4. The latest graded native and independent flux TE fields differ by about 3.7e−6, well below the observed margins in these two runs. Across all three levels, Claude’s unguarded direct solver on the exact mode differs from the finest flux field by TE 2.353e−2, 1.122e−2 and 1.102e−4. Close to the mode Claude's unguarded second level agrees with this reference to 3.72e−6 TE / 1.21e−6 TM. These results support both the failure and the conservative refusal described in the handoff.

An independent air-filled Dirichlet membrane calculation on the seven-edge outer contour places its lowest mode at **4.578472116 GHz** and the next at 5.717804 GHz. The finest conforming triangular cubic volume mesh had 51,832 unconstrained coefficients, with graded boundary segments. The first eigenfrequency is 215 Hz above the reported f* and the previous mesh moved by 346 Hz. The cavity calculation fills the entire outer contour with air and zero field on the boundary, as required to test this representation’s mathematical interior mode. It uses no coating, far-field data, Nyström assembly or sigma-min scan. The two lowest eigenfrequencies of a separate 73 × 41 mm rectangle agreed with the exact Dirichlet formula within 1 Hz. Direct export of the material and code conventions is retained in eigen.py and eigen.json.

**Decision.** Keep the flux solver as an independent reference for related connected material problems. Claude’s native fixed P3 controls at these frequencies cost 4.57/4.46 s and 409/418 MiB in the archived jobs. These different hosts and checks preclude a formal speed ratio. The tests provide no evidence of a general speed advantage for either research boundary formulation. A further combined-field implementation solely to bypass this particular guard has little value for the user's fresh-solve speed objective. The earlier exact bare-PEC square remains a separate known failure of this flux solver’s exposed-PEC equation.

## Reproduction

Set SURVEY to the source directory of Claude’s survey-rebuttal at `8a05f68`, with its sibling audit dependencies intact. Use the release NumPy/SciPy environment and psutil. Fresh process records include imports, geometry, both polarizations, diagnostics and field export, with peak process-tree RSS sampled at 25 ms and a 2 GiB sampled ceiling. Jobs shared a four-CPU Linux allocation. The 32.5 and 56.1 s fine timings reflect host contention, not a frequency-to-frequency speed comparison. Windows and a physical 32 GB desktop were not tested.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python run.py "$SURVEY" --cpu "$BENCH_CPU"
python score.py "$SURVEY"
# In the volume-study environment with Triangle 20250106, scikit-fem 11.0.0 and SciPy
python eigen.py
```

To rerun every job, start in a fresh copy with an empty results directory. To rescore archived arrays, run score.py alone.
