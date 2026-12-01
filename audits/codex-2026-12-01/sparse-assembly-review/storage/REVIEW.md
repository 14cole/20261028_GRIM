# Can shipping keep the nested prototype's memory saving?

**On Claude's 7,014-unknown mixed body, the existing ACA builder recovers the entire block-storage difference.** Forcing it to try compression instead of immediately storing a predicted-expensive list densely reduced the combined near/far arrays from 499,919,872 bytes (476.76 MiB) to 377,590,576 bytes (360 MiB). The latter byte count exactly matches Claude's nested result for both polarizations separately. The factors and their coefficients still differ between the methods. The test exercises the original 1e−12 list tolerance, 1e−11 sampled gates, solve and residual thresholds. No production file was edited.

## What changed

Shipping predicts whether compressing each far list would be worth its price. A small enough list whose predicted factors would occupy at least half its dense size is fetched once and kept as an exact dense block. The estimate starts from geometry/density and is updated by the ranks measured on pilot lists and the level below. The trial sets only DENSE_LIST_ENTRIES=0, so each actual nonempty far list goes through shipping's own cross approximation. The later measured-rank decision to store exact dense coefficients when the factors would occupy as much space still runs. Measuring the rank on more lists can also influence later rank guesses. The effect depends on the original shortcut's classifications on a given geometry.

## Mixed-material P1, 12 GHz

Shipping selected dense storage for 58 of 118 far lists. In the trial every list compresses. Shipping's two complete operators, including sample rows and retained metadata, use 246.39 and 245.50 MiB. The new operators use 188.12 and 187.10 MiB. For the underlying near/far blocks the new arrays use **189,333,704 TE and 188,256,872 TM bytes**, exactly the totals from the original nested timing archive. Shared oracle entries fell from 20,806,482 to 18,253,086. This count measures returned coefficients. Neither it nor the storage comparison counts distinct physical integrations.

The largest field differences against the original fixed P1 shipping field, over the 180 complex monostatic outputs, were 6.67e−12 TE and 9.37e−12 TM. They were 9.82e−11 TE and 3.74e−11 TM against the archived nested field. A separate complete far-list audit compared every row and column to exact regional coefficients. No individual list exceeded the 1e−11 comparison budget. The maximum across 118 lists and both channels was 2.17e−12. Summing contributions from all levels, physical and dimensionless row errors reached respectively 2.60e−12 / 2.84e−12 in TE and 2.21e−12 / 4.18e−12 in TM. These are data for this fixture. They do not establish a global accuracy guarantee on other cases.

The same 58 groups changed from 77.55 MiB in original dense arrays per channel to 19.29 MiB in TE and 19.16 MiB in TM. The 60 groups already compressed on the original build retained the same total sizes in both variants. The two 2-channel peaks dropped from 887.45–887.81 MiB to 771.09–771.38 MiB. This is a resolved **116.4 MiB / 13.1% whole-job saving** on this geometry.

## Airfoil control, P2, 2 GHz

Only 1 of 26 far lists on the 1,966-unknown airfoil was initially dense. Trial and original retained operators differ by under 0.2 MiB per channel. Original and trial queried 2,407,494 and 2,409,831 shared coefficients. The trial passed exhaustive physical and dimensionless checking on all 26 lists, with maximum cumulative row error 1.13e−12. The trial field differs by at most 2.03e−13 of peak from the original and by at most 6.48e−13 from same-mesh native Dense. This is a null control for memory.

## Complete-job time and decision

| Geometry | Stock wall times, s | Trial wall times, s | Stock → trial median peak, MiB | Stock → trial median process CPU, s |
|---|---|---|---:|---:|
| Mixed, 7,014 unknowns | 89.05, 81.49 | 125.92, 67.70 | 887.63 → 771.24 | 80.05 → 77.70 |
| Airfoil, 1,966 unknowns | 11.66, 11.39 | 12.67, 11.89 | 223.95 → 224.89 | 10.69 → 11.20 |

Mixed medians were 85.27 → 96.81 s. The large repeat spread precludes assigning a reliable speed change there. The airfoil showed no measurable memory benefit and slightly slower complete jobs. All successful jobs used one BLAS and assembly thread. The two fresh mixed stock jobs ran on CPUs 3 and 2 with overlapping wall times; the mixed trials and all four alternating airfoil jobs ran on CPU 2, with other host work varying. Peak values are the larger of the measured worker high-water mark and sampled tree peak. Every timing includes import, actual construction, factorization, both solves and export.

Keep this as a memory-specific lead. The existing ACA builder can recover the tested nested operator's memory benefit with every checked mixed-body row inside the original comparison limit. A memory-pressure rule merits held-out evaluation on geometries whose upfront shortcut flags enough groups to matter. It should also be priced on genuinely noncompressible lists, because the current heuristic exists to avoid unnecessary exploratory work there. Neither full-job timings nor the airfoil control justify making the bypass a general speed default.

## Scope and reproduction

The trial runs native GHOST releases on CPU Linux, one numerical thread per job. The driver launches a new interpreter, parses the original literal/deterministically generated geometry, performs both polarizations and 180 monostatic angles, writes the exported fields and captures per-process and sampled process-tree memory. Exhaustive checks run separately with their cost excluded from performance comparisons. Windows, a physical 32 GB desktop and a general recommendation across arbitrary geometries remain open.

Set GRIM_ROOT to production main at 394f782. Use the original survey folder layout, including the two older Claude studies, for mixed-fixture input reconstruction. The literal airfoil is shared with ../large/airfoil.geo. Use an available, otherwise idle CPU for fresh timings. Use a second writable extraction to preserve published receipts and remove its completed timing receipts to re-run. The stock worker in driver-error/ is an early reporting failure that tried to convert a dense list's unmeasured rank to an integer. The fixed data collector preserves the null rank. That run was excluded from every priced comparison and from all decisions about the solver.

    export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
    python run.py
    python job.py mixed cross audit-mixed audit-only
    python job.py foil cross audit-foil audit-only
    python score.py
    python verify.py
