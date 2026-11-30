# GHOST release validation, 30 November 2026

The distribution tested was main at `cfd8b3fd6e89789a05a7672292d9acb982bc5739`. A new Linux environment installed the root requirements. All 529 tracked files in the extracted distribution matched their Git objects. The Windows runs used the same production code and the pinned dependencies on GitHub-hosted Windows Server 2022 x64 with 16 GiB visible RAM. The Linux environment used Python 3.12.14, four CPU equivalents and a 16 GiB memory limit. Windows used Python 3.11.9.

## Representative job

The unchanged repository input `airfoil.geo` is 11.87 inches long. Its 19 named segments contain 350 straight primitives, PEC and two lossy magnetic dielectrics. Both jobs used Standard accuracy, Automatic mesh selection and Automatic backend selection. Each fresh process ran the desktop worker from the first geometry read through recovery and the final GRIM export. Both polarizations covered 180 monostatic angles from −90° through +89° in 1° steps. Timing excludes application startup and reference comparisons.

| Frequency | Selected backend and basis | Published panels | Largest system | Linux seconds / peak GiB | Hosted Windows seconds / peak GiB |
|---|---|---:|---:|---:|---:|
| 5 GHz | Dense P3 | 1,334 | 6,100 | 30.19 / 2.185 | 42.11 / 1.975 |
| 15 GHz | Compressed P3 | 3,744 | 17,086 | 159.11 / 1.971 | 170.35 / 1.638 |

Both the native quality and mesh-convergence gates passed for both channels. Linux uses the process peak RSS, and Windows uses the peak working set. The figures above are the first completed representative pair on each host. Different hardware, runtime versions and allocator behavior preclude attributing the time or memory differences to the operating system alone.

Maximum differences between the two platforms' complex exports, divided by the Linux reference peak for that channel, were 7.66e−15 TE and 3.27e−13 TM at 5 GHz, and 8.12e−13 TE and 3.82e−13 TM at 15 GHz. Earlier archived fields, including an explicit Compressed run at 5 GHz, agreed within 2.71e−12 on both platforms. The regression limit set before the runs was 1e−8. A second fresh Windows VM ran the complete downloadable desktop kit. At 5 GHz it recorded 29.44 s and 1.959 GiB, and at 15 GHz 157.84 s and 1.643 GiB. It selected the same meshes and backends. Across both Windows runs, the largest difference from the fresh Linux airfoil fields was 1.50e−12 of the corresponding channel's peak. These comparisons establish reproducibility on the same modeled input.

At 5 GHz dense factorization occupied 11.61 seconds on Linux and 19.28 seconds on Windows. At 15 GHz compressed assembly occupied 110.21 of 159.11 seconds on Linux (69%) and 107.66 of 170.35 seconds on Windows (63%). The Linux geometry reader took 1.45 and 0.80 milliseconds. Export took 0.093 and 0.128 seconds. See the raw stage counters for each run. Several counters include work already measured by other counters, so summing them overcounts time.

## Independent physical check

At 5 GHz the Linux release also solved a translated PEC cylinder, 32.5 mm in radius, over 180 full-circle monostatic angles. A separate cylindrical-wave series supplied the complex TE and TM references with absolute amplitude and translation phase. With a 192-sided inscribed approximation, the largest complex errors were 0.0524% TE and 0.0615% TM. Scattering-width errors were 0.0075% and 0.0085%, respectively. Doubling the input from 96 to 192 sides reduced the complex errors by about fourfold. Geometry approximation contributes to these errors. The airfoil's independent physical error remains unmeasured. The exact inputs, arrays and series are in `analytic/`.

## Previously stalled notch

The eight unsplit PEC edges were tested at 2.5 GHz in meters, over 180 full-circle monostatic views (0° through 358°). Automatic selected Dense, published a 53-panel P1 result and passed both quality checks. On Linux, the integrated GRIM entry opened the file in Geometry, executed GHOST's solver on its Qt worker and reimported the exported dataset. This took 1.21 seconds from Load through export and 1.38 seconds through reimport, at a 314 MiB peak for the integrated GUI. Successful calls were observed in the table, far and near native kernels.

With the native Windows Qt platform, GHOST loaded the four bundled DLLs and resolved all 25 declared exports. The automatic solve took 1.47 seconds from geometry load to export and used a 261 MiB peak working set for the GHOST window. Maximum differences against the archived Linux fields were 6.67e−16 TE and 1.51e−15 TM. On both platforms the native, NumPy and scalar quadrature regressions passed all 18 subcases. Native library availability for BoR was checked, and the numerical runs exercised 2D monostatic scattering.

## Windows launch and release decision

On a clean checkout of the tested commit, the delivered validation kit started the actual `Launch_GRIM.bat`. Windows reported a visible GRIM top-level window after 4.97 seconds and a normal exit after closing it. GHOST then completed the GUI notch and both airfoil jobs. The final runner reported a Xeon Platinum 8573C with two cores and four logical processors. Both the setup and validation kit were exercised on Windows Server 2022. The physical 32 GB Windows desktop remains the final hardware check.

An initial version of the launcher probe supplied a null Win32 job name that its Python binding rejected before starting any application. A unique name corrected the test harness. The first Windows airfoil pair was retained, and the corrected complete kit passed on the next VM. The Actions branches contain validation code only and are separate from the tested distribution. [Initial Windows notch](https://github.com/14cole/20261028_GRIM/actions/runs/46472272537) · [First Windows airfoil pair](https://github.com/14cole/20261028_GRIM/actions/runs/46472855525) · [Complete desktop-kit run](https://github.com/14cole/20261028_GRIM/actions/runs/46473998976)

The numerical results support keeping the shipping Standard/Automatic workflow and both linear solvers. Each solver was selected on a routine input. The GUI tooltip and one solver guide incorrectly described the GUI default as Compressed, and the separate exploratory guide misidentified its script's default. PR 10 corrects this guidance. A physical desktop pass would complete the proposed release validation. These workloads cover an approximately 12-inch airfoil and small regression fixtures. Larger models and user-specific designs require their own performance measurements. [Help correction, PR 10](https://github.com/14cole/20261028_GRIM/pull/10)

## Reproduce

- `bench/README.md` gives the fresh-process benchmark commands, input properties, archived comparison details and scope of the timers. Linux raw fields and profiles are under `bench/results/`. The Windows counterparts are under `hosted/airfoil5/` and `hosted/airfoil15/`.
- `gui/README.md` describes the integrated Linux GUI test. `hosted/native-notch/` holds the Windows native GUI export and `hosted/initial-notch/` the offscreen Windows control.
- Run `python verify_fields.py` from this directory to cross-check Windows versus Linux directly. Run `python bench/compare_airfoil.py bench/results` and `python bench/compare_airfoil.py hosted` to repeat each platform's comparison to the archive.
- For a physical x64 Windows desktop, extract `GHOST-desktop-check-cfd8b3f.zip` beside the release's `Setup_GRIM.bat` and double-click `Run_GHOST_release_check.cmd`. The kit saves each attempt separately under `GHOST_release_checks`. Use a writable folder and the project-required Python setup.
