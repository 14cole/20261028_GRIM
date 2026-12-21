# What the Windows comparison measures

G2D-0019 revision 1 · Research evidence · Native AMD64 Windows · 21 December 2026 UTC

## Identity and workload

| Arm | Git commit | Tracked tools/GHOST tree |
| --- | --- | --- |
| A · Dec 10 | [6a1e8a5af4982c1942a7472cff0f82a1ed533bf7](https://github.com/14cole/20261028_GRIM/commit/6a1e8a5af4982c1942a7472cff0f82a1ed533bf7) | `2110925bd75a21fbc345a344d414eb267472bf5e` |
| B · Dec 13 | [8b7f11c267c0ea1b7b5ba757f4e645ae466cac84](https://github.com/14cole/20261028_GRIM/commit/8b7f11c267c0ea1b7b5ba757f4e645ae466cac84) | `4293162835af4bbfe2cc479be218aca114d2c9e9` |
| C · Dec 15 | [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) | `dd7d372d3ad4619c20c3316508ff661fc354b56c` |

All three historical exports are unpatched. Each uses the libraries distributed in its own tree. The [pinned Windows protocol](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/WINDOWS.md) specifies the measurements. The [source generator](https://github.com/14cole/20261028_GRIM/blob/c228d43110d13ff2e5d4797e45387257ca7b239c/src/scenes.py) specifies the asymmetric loops, including their orientation and offsets. The separate QR study used a different mesh recipe. Its data cannot fill a gap here.

| Key | GHz | Material and geometry | Input units |
| --- | --- | --- | --- |
| metal | 2.15 | PEC, asymmetric closed contour, nominal radius 0.181 and 1,080 edges | m |
| magnet | 1.56 | Lossy magnetic dielectric, εᵣ = 5.2 − 0.09i and μᵣ = 1.7 − 0.04i, 500 edges | m |
| pair | 1.45 | Two unequal skewed boundaries of 260 edges each. εᵣ = 3.4 − 0.08i and 9 − 0.14i, μᵣ = 1. Centers (−0.114, 0.016) and (0.109, −0.032) | m |
| coat | 1.55 | Asymmetric lossy coating, εᵣ = 8.5 − 1.8i and μᵣ = 1, eccentric PEC core offset (0.028, −0.017), two 344-edge contours | m |
| grain | 1.13 | Type 5 inner interface, εᵣ = 100 inside 3.4 − 0.08i, μᵣ = 1, two 260-edge contours with the same offset as coat | m |
| sheet | 1.22 | Isolated sloping resistive sheet from (−0.17, −0.02) to (0.18, 0.051), impedance 120 − 35i Ω | m |
| gap | 1 | Two disjoint quadrilaterals with a 0.6 mm gap. Left εᵣ = 3.4 − 0.08i, μᵣ = 1. Right εᵣ = 2.2 − 0.18i, μᵣ = 1.1 − 0.015i | m |
| dielectric | 1.46 | Asymmetric dielectric, εᵣ = 3.4 − 0.08i and μᵣ = 1, 512 edges | m |
| air1…air10 | 1–10 by 1 | Tracked airfoil.geo, PEC with materials (εᵣ, μᵣ) of (101.19 − 11.88i, 3.45 − 3.47i) and (7.41 − 0.40i, 2.02 − 0.62i) | in |

All are monostatic, global P1, 0° through 360° inclusive at 1° increments, VV = TE and HH = TM. Each successful job returns 722 complex amplitudes, including both endpoints. Each frequency builds its own mesh with the historical mesher. The timed jobs use Automatic factorization, automatic RHS compression, maximum batch 256, automatic dense residual storage, double precision, mirror LU disabled, condition estimation enabled, and the revision's own unmodified accuracy and fitting rules. B and C keep their 1,024 extended-cluster cutoff. A predates that code. The kit requests diagnostic returns with strict quality exceptions disabled. A false quality flag still fails our study. It cannot qualify a timing result.

## Measurement boundaries

- Hardware is an AMD Ryzen 7 9800X3D, eight cores and 16 logical processors, affinity across all 16, 31,849 MiB visible RAM. Windows 11 Core 26H2 build 26300.10251, Balanced, default overlay. Python 3.13.18 x64, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2, Git 2.50.1.windows.1. NumPy and SciPy pool versions reported by the native query were OpenBLAS 0.3.31.188.0 and 0.3.30, pthreads, SkylakeX kernels. The host inventory sees the one-thread initial environment. Instrumented solve metadata records actual thread reservations.
- Single local worker per timed job, sequential fresh Python processes in A/B/C, B/C/A and C/A/B order. Separate one- and four-thread settings for both assembly and BLAS. The kit removes inherited solver overrides and initializes common thread variables to one before the explicit execution scope. Cold means a new process. File caches, clock speeds and other desktop workload remain uncontrolled. No priority, power or global scheduler setting changes.
- Solver time starts just before execution scope entry, after imports and snapshot construction, and ends just after scope exit. Solver CPU uses the worker's process counter. Cold process wall runs from just before launch to process exit including imports, JSON output and up to a polling interval. Both exclude Git export, parent result verification and numerical audits. Tree CPU is sampled and can miss final activity. The 0.1-second tree sampler also records private bytes, RSS, free RAM and system commit headroom. The worker records Windows peak working set and peak pagefile usage through its solve. Tree sums may double count shared pages or miss brief peaks.
- One sweep contains the same 1 GHz jobs as the nine-control group. Across both groups there are 18 distinct frequency/case settings per thread budget. Full-sweep time is a sum of ten single-frequency solver times per arm and round. Peak memory is the maximum across that round. No total combines controls and sweep or estimates a parallel GUI run. First-attempt and returned-result comparisons are reported separately. A real fresh-process restart leaves the first failure in the attempt ledger. A missing cell invalidates its entire full-round sum. Subset comparisons name the frequencies included. Pairing uses the same round numbers. Percent saved is 100 × (1 − median C / median baseline). Per-pair percentages have their own median and range. With at most three pairs these are descriptive statistics.
- For dense LU the assembly proxy is the `operators` stage. For H matrices it is `hmatrix_assembly`, matching the kit. Separately recorded `compressed_assembly` is broader. Parallel or nested stage counters overlap. In particular, summing `operators`, H assembly, `linear_solve` and `rhs_compression` would double count. Angular time includes solves nested under the sweep. Recovery diagnostics come from separate captures. Query totals count paired requests once only when the metadata explicitly reports two shared targets. Requested entries can repeat. Unique matrix locations cannot be inferred from them.
- All workers run behind a parent-controlled start barrier under a kill-on-close Windows job. The parent requires 12 GiB plus 1 GiB free at admission, samples for a 512 MiB live desktop reserve and a 12 GiB tree private limit, and imposes a one-hour worker timeout. The solver retains all its own forecasts and incremental gates. Diagnostic I/O, array snapshots and memory observations do not enter the clean timings.

## Numerical definitions

Every clean field is checked against C of the same frequency, budget and round when available. If C is absent, results have a separately identified comparison anchor. Each score uses the reference peak in that polarization. Same-mesh reference fields come from an independently assembled C dense system with direct RHS solves where admitted. The complex error is |u − uᵣ| / max |uᵣ|, limit 1e−10.

The clean kit retains amplitudes and metadata. It does not retain solution vectors. Extra instrumented runs capture the actual RHS b, delivered x and retained residual b − Hx for every block. Snapshot hashes, mesh digests, dimensions, RHS equality and field digests bind the captures to the timing records. Equal returned fields do not prove equality of unobserved coefficients. Audit counts refer to captured vectors. Bitwise field matches and differences are tabulated separately.

For residual r = b − Ax the physical error is ‖r‖∞ / (‖A‖∞ ‖x‖∞ + ‖b‖∞). Let Dᵣ and D𝚌 be the diagonal matrices of the solver's positive row and column scales including block balance when used. The equilibrated error is ‖Dᵣ⁻¹r‖₁ / (‖Dᵣ⁻¹ A D𝚌⁻¹‖₁ ‖D𝚌x‖₁ + ‖Dᵣ⁻¹b‖₁). Both limits are 1e−12 per column. The condition screen is 1e6. Independent numerator and denominator calculations verify the dense release routines. The retained-system term b − Hx and operator term (H − A)x use the same denominators. They sum as vectors. Their norms can cancel and cannot be added to recover the full error. Direct LU comparisons also include ‖x − xᴸᵁ‖₂ / ‖xᴸᵁ‖₂.

The product H operator checks are distinct from any solution residual. A checks a deterministic calibration sample. B and C also draw a fresh independent holdout for the 1e−11 operator limit. Clean random draws are left untouched. Controlled draw replays are explicitly labeled and excluded from all clean timing. The sampled solution guard and the all-row screens are separate quantities.

Supplemental measures use magnitude error |20 log₁₀(|u|/|uᵣ|)| and absolute wrapped phase in degrees at strengths ≥1e−4 of the corresponding reference peak. The exploratory limits are 1e−5 dB and 1e−5°. Below that strength, compare the peak-normalized discrepancy to 1e−4 sin(1e−5°) ≈ 1.74533e−11. No phase is assigned at a zero. Report both neighboring angles around the weakest signal. The primary tolerance is never adjusted by these exploratory results.

## Files, provenance and evidence limits

The original clean workers query the native far library in each isolated export. Additional captures checked far, near and table binary hashes. A successful query is weaker evidence than a trace of every call. Every instrumented automatic capture reported the requested assembly and BLAS grants. The H inverse builder reported one BLAS thread in all 84 channel records. A lacks the independent validation seed field. Neither historical clean workers nor separate captures allow reconstructing every failed timed random draw.

| Library | SHA-256 |
| --- | --- |
| A far | `aa1bfa7c4eab8de6063818768c586efd03d2c8ce290159f2b473fe7ac27959ff` |
| B far | `dff10d91843515c931428fb31a358cadf1d99eea41210cb98fde0b29e2f8a241` |
| C far | `1bf5122fcd5de7a8a09bff11597a3655cf6f240047329ae11aa008ab0e4570ba` |
| All near | `8e65a4e613ee3bf83e5b53c9bb6bffdede3fb86b0cb87f5c021a727837e40cb2` |
| All table | `cf6144a802fac9787ed58b797069b8b97176cf192584c2e088e92a80d7ca628a` |
| Kit checksum list | `e179206f525ee702dcb00a64ca86bc6a59d77037577a15bef14cd28d8de5b255` |

The first detailed host dump was at 01:06:12 UTC, after the four-thread controls. The kit's host identity checks and initial manual resource and power checks predate those controls. The second detailed dump was at 04:47:37 UTC. External CPU load estimates cover 80 completed new four-thread sweep jobs and 162 one-thread jobs. Medians were 2.86% and 2.75%, with maxima 5.15% and 9.42%. The original 81 four-thread controls lack the extra CPU and overlay samples. Five tree polls per budget were incomplete. The first failed process duration is estimated from its Windows log creation and last-write times. Its failed peak and CPU are unknown.

For each instrumented replay, use the largest recorded execution plan peak and compare it with the sampled tree private high-water mark. Separate clean counters are bound by case, arm, thread budget, backend, input and returned field digest. This is a comparison against a replay estimate. Plan peaks, measured whole-process totals and admission limits cover different scopes. Hardware bandwidth, exact in-kernel allocation peaks, dynamic clock frequency and isolated I/O time are unavailable. The external timing record does not expose the complete assembly seed history or unique coefficients. No adjustment to a resource or numerical rule was made.

## Independent checks above direct capacity

A fresh C double-precision coefficient oracle rebuilds each mesh and both excitations with no cutoff or dropped routes. Each RHS must be bit-identical to each source. Matrix queries cover every row and column once per channel. Blocks of 512 rows by at most 1,024 columns are assembled into complete stripes. Temporary double magnitudes support row and column balancing including the coupled-interface block step. Identical solution arrays share the same matrix multiplication. Every source retains its own operator residual and comparison. The dense release denominators and the separate direct implementation must agree on threshold decisions. Stored numerators and denominators supply a third check.

Calibration against direct LU covers 1, 4 and 7 GHz and all six settings per frequency. In-memory references additionally compare 64 coefficient rows per polarization. The first 1 GHz calibration discovered a missing lazy coupling layout before balancing. It is preserved as invalid and supplies no primary results. The corrected row checker had zero classification disagreements in the three calibrated cases. The largest absolute difference in either backward error was 8.90e−17 or less.

The spot check at 9 GHz VV regenerates the 25,672² entries in differently sized queries. A and C columns at 346°–348° use contiguous NumPy summation in place of the original full matrix multiply. For the largest equation in each fresh column, represent the binary64 inputs exactly as signed multiples of 2⁻¹⁰⁷⁴. Sum the complex products and RHS difference as integers in units of 2⁻²¹⁴⁸. The final conversion, magnitude and norms are floating point. This checks the residual calculation on the regenerated equation. The underlying physical formulation, quadrature and discrete coefficients are still shared.

## Physical references

At 2.15 GHz the asymmetric PEC control retains the original 1,080-edge polygon and splits each straight edge into 1, 2 and 4 elements without moving corners. A second series uses clockwise regular polygons inscribed in a 0.14 m PEC circle, with 128, 256, 512 and 1,024 edges. C uses four threads, global P1 and automatic CPU dense LU. Every mesh returns 361 samples per polarization. The separate cylindrical-wave series uses the outgoing Hankel function of the second kind and the exp(+iωt) convention. For HH take the Bessel-to-Hankel ratio at each order. For VV take the derivative ratio via the neighboring orders. The bare amplitude B is 4i times the order-zero ratio plus twice the alternating positive-order sum inside the same factor. Width is |B|²/(4k). Orders through 32 and 52 agree within 1e−14 relative. These are specific convergence checks. No smooth-boundary or continuum certification is inferred for the airfoil.
