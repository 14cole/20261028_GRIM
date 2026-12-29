# Compare paired PO outputs offline

Run Python 3.12 with NumPy. No GUI, solver installation or writing to the application checkout is required. This is an experimental companion for the current complex radar-frame PO format at the reviewed commit. It evaluates the levels present in the files and does no solving. To compare the supplied 5 GHz examples from this directory, run the following in Bash with a new output directory.

```bash
python compare.py ../maxwell/po_{four,cup}_5_1_all.grim \
 --check ../maxwell/po_{four,cup}_5_1_hyb.grim \
 --meshes ../maxwell/{four,cup}1.stl --out my_comparison
python test.py
```

For two results of your own, use `python compare.py A.grim B.grim --out study`. Use `--meshes A.stl B.stl` to verify the actual mesh bytes against their recorded digests. Without this option the manifests identify the meshes by their recorded digests only. For a second pair with different solve settings on the same inputs, add `--check A2.grim B2.grim`. Within each pair, use the same solver mode, reflection policy, normals and angular edge settings. The observed reflection count may differ between models in automatic mode.

The output uses the union of the exact sample coordinates, in order of GHz, azimuth, elevation, polarization. Missing levels remain blank. Signed change is B minus A, positive for a larger level in B. Depth uses a single peak across all input fields. A second pair gives another signed change and a sign comparison. Agreement cannot prove a change is physically correct. The sign of changes at numerical zeros or weak levels is especially uncertain. The floor is 10 log₁₀(4π|F|² + 10⁻¹⁰⁰). Each folder includes the response file digests and selected provenance fields, without absolute paths. Existing output directories are rejected.

The script checks selected provenance and data fields, without authenticating who generated the file or revalidating the solver's internal response hash. It does not validate that a separate material file is unchanged. For multi-block meshes check the assignments manually, including duplicate labels. It reads each full response into memory and is intended for modest comparisons. Only use trusted input files.

The output folder `demo` is from the bundled examples. Tests verify all 216 samples per pair, reversed input array order, 12 missing cells, duplicate azimuth rejection, mismatched mesh and solver-mode rejection, swapped check files and the no-overwrite behavior. The tests deliberately change fixture data in a temporary folder to exercise the reader.
