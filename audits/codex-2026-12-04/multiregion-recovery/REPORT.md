# A multi-region case that exercises the certified Automatic recovery

Certified Automatic at 15 GHz recovered both of its original mesh candidates after genuine Compressed condition-probe stalls. The final field agrees with stock Dense on a separate Linux machine to 2.50e-16 TE and 7.19e-16 TM over 180 monostatic angles. The local job used a 6 GiB grant and peaked at 4.979 GiB.

The input combines a closed 11.33 m wide PEC pentagon and a 23.3 mm by 30 mm lossy magnetic dielectric rectangle separated from the tip by 60 mm in air. Its permittivity is 2.4 − 0.006i and its permeability is 0.42 − 0.001i. The refractive index stays close to one and the impedance differs appreciably from air. The shipping regional layout identified one conductor boundary and one transmission interface, with distinct air and material wavenumbers. It gave each dielectric-interface node an unknown on each side. The rectangle is small and detached; the result covers this arrangement only.

| Public run | P2 | P3 | Wall | Peak tree RSS |
|---|---|---|---:|---:|
| PR at 1f64447, certified Automatic, 6 GiB | Compressed probe stalled; Dense admitted at 3.737 GiB, residual in RAM | Compressed probe stalled; Dense admitted at 4.982 GiB, residual on disk | 754.3 s | 4.979 GiB |
| Baseline at 5d39208, funded explicit Dense, 13 GiB | Dense | Dense | 220.0 s | 10.543 GiB |

Both runs called `run_fresh` with both polarizations and angles 0–358° in 2° steps. Both passed the shipping quality and mesh-convergence checks. The two hosts and memory grants differ, so the times describe separate jobs. The field agreement measures backend equivalence on this mesh. The measured mesh change was 0.12756 dB and 6.0766e-4 in normalized complex amplitude. The peak-normalized difference between the two backends uses each channel's maximum absolute reference amplitude over all 180 samples.

The initial whole-request forecast admitted only Compressed. On each mesh, the Compressed TE condition probe hit its GMRES cap. Dense passed the active preallocation guard for 9,832 and 14,748 system unknowns respectively. P3 had 4,896 panels and 14,688 mesh nodes, including 60 transmission-interface nodes. The published condition estimate was 49,177.69 and the maximum relative residual was 1.216e-14. Source checkout 1f64447 was immutable. The later exception-order correction at 25923c1 changes dispatch for NumPy linear algebra errors; neither failed call here raised that exception. The trace observer logged actual allocations, failures and material layouts and passed arguments and results through.

The baseline Dense job ran on a separate hosted Ubuntu runner, Actions run 47443641955. Its P2 and P3 mesh fingerprints matched the candidate's reconstructions from the literal geometry, mesh family, polynomial degrees and product mesh builder for both polarizations. The SHA-256 hashes cover node coordinates, element connectivity and primitive IDs. The reference job's live library map included GHOST's far and table .so files and OpenBLAS. A local certified 0.1 GHz control loaded the same shipped kernel filenames. The long local recovery process did not capture its own final library map.

Single recovered job, one geometry, Linux only. Neither setup was a physical 32 GB desktop. No Windows run on this fixture. The funded comparison is a different backend running on the same discretization. Whether stock Automatic would ultimately lose this mixed case at 6 GiB was not measured.

## Reproduction and raw data

Use the commands in README.md to reproduce the product run and .github/workflows/multiregion-recovery.yml for the independent Dense reference. This directory contains the exact geometry, scripts, both field arrays, status records and compressed external RSS traces sampled at 20 ms. RESULTS_MANIFEST.json records hashes of all raw and scored files.

```sh
python mesh_digest.py product mixed15.geo 15 8 > results/mixed15_hp8_digest.json
python verify_mesh.py
python score.py results/mixed15_6 results/reference/funded
python summarize.py
```

The reference artifact ZIP digest is ffea29ec1ba667629f3d83d04e6fe792ff48383292e998467735a6a431d60192. The unpacked data are committed here. Score comparisons use the raw `.npz` arrays rather than rounded plots or exported decibels.
