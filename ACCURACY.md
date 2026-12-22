# Accuracy and failure analysis

## Ordinary monostatic delivery

Each implementation received 20 independent same-mesh comparisons at each of two thread budgets. One case contributes 722 columns. Every returned column uses all original equations. Physical and equilibrated limits are 1e−12 and complex-field discrepancy is limited to 1e−10 of the dense peak in each polarization. The reported union counts columns with any violation once. The two thread budgets repeat the same physical test set.

| Arm | T | Columns | P | Q | F | Union | Peak p | Peak q | Field |
|---|---|---|---|---|---|---|---|---|---|
| stock | 1 | 14440 | 0 | 4494 | 1425 | 4497 | 1.78e-13 | 6.08e-10 | 4.35e-9 |
| stock | 4 | 14440 | 0 | 4494 | 1425 | 4497 | 1.78e-13 | 6.08e-10 | 4.35e-9 |
| old | 1 | 14440 | 0 | 1683 | 727 | 1683 | 2.62e-14 | 4.49e-11 | 5.01e-10 |
| old | 4 | 14440 | 0 | 1683 | 727 | 1683 | 2.62e-14 | 4.49e-11 | 5.01e-10 |
| new | 1 | 14440 | 0 | 0 | 0 | 0 | 2.62e-14 | 5.42e-13 | 7.07e-11 |
| new | 4 | 14440 | 0 | 0 | 0 | 0 | 2.62e-14 | 5.42e-13 | 7.08e-11 |

The exact failing angle sets were identical at one and four threads. The table below gives physical / equilibrated / field miss counts **per thread budget** and worst candidate errors across both. [Case results](results/cases.csv) · [VV and HH](results/channels.csv) · [Angle masks](results/miss-angles.csv) · [All per-angle values](results/angles)

| Case | N | Stock | Frozen | Candidate | Peak q | Peak field |
|---|---|---|---|---|---|---|
| notch | 1744 | 0/0/0 | 0/0/0 | 0/0/0 | 4.2e-15 | 2.14e-13 |
| insert | 1808 | 0/0/0 | 0/0/0 | 0/0/0 | 9.97e-14 | 3.8e-13 |
| extreme | 3072 | 0/722/575 | 0/600/182 | 0/0/0 | 7.16e-14 | 4.6e-13 |
| cyl768 | 3072 | 0/722/56 | 0/361/0 | 0/0/0 | 2.79e-13 | 1.26e-11 |
| ecc | 1510 | 0/361/0 | 0/0/0 | 0/0/0 | 5.42e-13 | 7.08e-11 |
| loss | 1510 | 0/82/0 | 0/0/0 | 0/0/0 | 8.25e-14 | 1.06e-12 |
| cyl384 | 1536 | 0/181/0 | 0/0/0 | 0/0/0 | 6.11e-14 | 8.11e-13 |
| pebbles | 4082 | 0/0/3 | 0/0/0 | 0/0/0 | 1.41e-15 | 4.54e-12 |
| xfer_skew | 1510 | 0/677/291 | 0/361/307 | 0/0/0 | 4.72e-14 | 8.46e-12 |
| xfer_p2 | 3020 | 0/722/361 | 0/361/238 | 0/0/0 | 4.48e-14 | 2.53e-12 |
| xfer_mag | 1510 | 0/554/139 | 0/0/0 | 0/0/0 | 1.01e-13 | 1.4e-11 |
| xfer_three | 1940 | 0/0/0 | 0/0/0 | 0/0/0 | 3.28e-15 | 1.01e-13 |
| xfer_loss | 1510 | 0/473/0 | 0/0/0 | 0/0/0 | 3.49e-13 | 9.05e-12 |
| xfer_weak | 1510 | 0/0/0 | 0/0/0 | 0/0/0 | 9.41e-15 | 1.66e-13 |
| shield | 1667 | 0/0/0 | 0/0/0 | 0/0/0 | 5.46e-15 | 1.27e-13 |
| strips | 1331 | 0/0/0 | 0/0/0 | 0/0/0 | 1.58e-15 | 2.6e-13 |
| magnet | 1768 | 0/0/0 | 0/0/0 | 0/0/0 | 1.73e-14 | 1.07e-13 |
| backed | 1657 | 0/0/0 | 0/0/0 | 0/0/0 | 3.88e-14 | 3.7e-13 |
| gap | 1936 | 0/0/0 | 0/0/0 | 0/0/0 | 1.85e-16 | 2.12e-13 |
| loose | 2055 | 0/0/0 | 0/0/0 | 0/0/0 | 9.31e-16 | 2.14e-13 |

The eight main families are represented by `notch` (PEC), `shield` (impedance), `strips` (sheet), `magnet` (magnetic dielectric), `backed` (coating), `insert` (nested), `gap` (multiple bodies) and `loose` (sheet with a body). The test set also contains all six material transfers, the circular and eccentric checks, strong loss and the irregular multi-body `pebbles` case. P2 is confined to `xfer_p2`. The experiment covers selected geometries, mesh orders, materials and validation draws.

## Why the failures changed

For one thread the table gives the maximum original equilibrated error, the retained-system contribution and the operator approximation contribution. The latter two are normalized by the dense reference. Entries are maxima over all columns and can have different locations. H denotes the sum of both retained operators. The [data dictionary](DATA.md) defines the independent replay, the sign convention and the accounting for shared evaluations.

| Case | Arm | q | Retained q | Approx. q | Field | Corrected cols | H MiB | Coefficients |
|---|---|---|---|---|---|---|---|---|
| extreme | old | 4.49e-11 | 9.42e-12 | 4.27e-11 | 2.15e-10 | 0 | 143.21 | 4433150 |
| extreme | new | 7.16e-14 | 5.87e-16 | 7.16e-14 | 4.49e-13 | 43 | 146.56 | 4464015 |
| cyl768 | old | 3.93e-12 | 2.78e-13 | 3.91e-12 | 1.29e-11 | 0 | 141.85 | 4392479 |
| cyl768 | new | 2.79e-13 | 2.78e-13 | 4.39e-15 | 1.26e-11 | 0 | 144.95 | 4414751 |
| xfer_skew | old | 9.63e-12 | 8.77e-12 | 3.45e-12 | 5.01e-10 | 0 | 64.50 | 2186075 |
| xfer_skew | new | 4.72e-14 | 4.71e-14 | 1.62e-15 | 8.46e-12 | 290 | 64.88 | 2189390 |
| xfer_p2 | old | 6.96e-12 | 4.26e-14 | 6.96e-12 | 4.09e-10 | 0 | 158.98 | 5428072 |
| xfer_p2 | new | 4.48e-14 | 4.26e-14 | 9.31e-15 | 2.53e-12 | 0 | 162.58 | 5590538 |
| ecc | old | 5.51e-13 | 5.42e-13 | 5.92e-14 | 7.08e-11 | 0 | 64.69 | 2187645 |
| ecc | new | 5.42e-13 | 5.42e-13 | 2.81e-16 | 7.07e-11 | 0 | 65.01 | 2190030 |

* On `extreme`, the frozen solve and operator terms each exceeded the full-error limit. The candidate reduced the retained contribution after 43 corrected solve columns and reduced the approximation term by over two orders of magnitude. One fit used the full 512 weight cap. The paired trials show additional work and retained storage on this case.
* On `cyl768` and `xfer_p2` the candidate passed without a recorded direct correction. The lower approximation errors are consistent with the change in fit. On `xfer_skew`, 290 solved columns were corrected per thread budget. A basis column may support multiple angles. Do not assign a correction count to the same number of returned azimuths.
* The smallest observed frozen failure was the 1,510-unknown `xfer_skew`. Another transfer, `xfer_p2`, had 3,020 unknowns. For the high-contrast circular failure use `extreme`. Run the complete 256 + 105 batches at the original frequency and degree. The [scene files](results/scenes) and [mesh table](results/meshes.csv) give exact portable inputs. There was no search for a mathematically minimal mesh.
* The closest ordinary candidate field result was `ecc` VV at 183°. Passing here leaves limited margin on related meshes. Maximum candidate dB and phase changes above the amplitude floor were 2.61e-9 dB and 2.05e-8 degrees. Every ordinary candidate sample was above the diagnostic amplitude floor. The complex check covers all samples regardless of amplitude.

The regular candidate had 666 corrected factor columns in 8 recorded calls over both budgets. Eight VV sweep fallback events occurred across the two budgets, one each on `ecc`, `cyl384`, `xfer_mag` and `xfer_weak` per budget. In each event the metadata reports 361 solved columns, zero accepted basis batches, zero fallback columns and one small batch. The same event pattern occurred on stock and frozen. These counters provide no evidence of discarded reconstructed answers or a switch of backend. The factors reported 0 GMRES columns and 0 inverse dense fallbacks. On the sampled product path the maximum recorded sampled backward error was 1.97e-14. These are diagnostics inside the compressed solve. The independent full-row check establishes the results in the first table.

Complete field hashes agreed between budgets on 3 of the 20 candidate cases. On `extreme` the candidate had 4,464,015 shared coefficient requests with one thread and 4,463,719 with four, although both budgets retained the same bytes and ranks. The maximum difference between their fields, relative to the one-thread peak in the corresponding channel, was 1.57e-13. The field threshold always uses the matching independent dense reference. [Paired diagnostics](results/paired-diagnostics.csv) shows differences in ranks, storage and counts too.

## Reproduction and platform comparison

The [historical comparison](results/prior-windows.csv) matched the 42 available G2D-0062 stock, frozen and reference fields and all 168 RHS and 168 solution batches byte for byte. The P1 near DLL path was used on eligible work. On `xfer_p2` the DLLs loaded, but 7,734 unsupported panel interactions went through the stock path and zero radial calls were eligible. The proxy was active. This is mixed execution on P2.

Against the [Linux overlap](results/linux.csv), all selected ordinary frozen and candidate violation counts agreed. The selected mesh hashes matched for backed, gap, insert, loose, magnet, notch, pebbles, shield, strips. They differed for cyl384, cyl768, ecc, extreme, loss, xfer_loss, xfer_mag, xfer_p2, xfer_skew, xfer_three, xfer_weak. Matching counts alone cannot establish cross-platform identity. Within Windows each comparison used the identical discretization and excitations. The following stock counts differed from the kit on the selected cases. The same differences apply to both Windows budgets.

| Case | Mesh match | Windows Q | Linux Q | Windows F | Linux F |
|---|---|---|---|---|---|
| extreme | False | 722 | 722 | 575 | 604 |
| cyl768 | False | 722 | 722 | 56 | 26 |
| loss | False | 82 | 81 | 0 | 0 |
| cyl384 | False | 181 | 174 | 0 | 0 |
| xfer_skew | False | 677 | 678 | 291 | 307 |
| xfer_mag | False | 554 | 554 | 139 | 90 |
| xfer_loss | False | 473 | 476 | 0 | 0 |

The Windows runs use new references at each ordinary thread count. Some Linux rows come from the earlier frozen campaign. Differences in operator assembly, linear algebra and generated mesh bytes cannot be separated by comparing these tables alone. The ordinary candidate result does not cover the forced fallback. See [recovery](RECOVERY.md) and [independent physical comparisons](PHYSICS.md).
