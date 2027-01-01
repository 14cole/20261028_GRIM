# Desktop plans and complete sweeps

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota with four native and BLAS workers. Use a fresh process for each entry, one large solver run at a time. Short checks, builds and report generation share the host. The early plan calls overlapped a low-priority Bempp smoke test. The machine has a 16 GiB memory limit. The solver applies a smaller limit based on available memory, which varies with host load. GB are decimal. MiB are process peak RSS. The case is the 100 inch assembly rocket at 360 equatorial azimuths and four complex polarizations. **The true RCS is unknown.**

PEC denotes bare metal. Loaded uses the 100 + 15j Ω impedance condition. Layer resolves 2 mm with relative ε = 2.72 − 0.08j and μ = 1.15 − 0.02j. Bevel applies the [flat cap construction](BEVEL.md). Explicit here uses the default miter check. Legacy restores the old edge ordering for comparison with the earlier controls. The other calls use the library as shipped. Use [the sweep definitions](../checks/large_cases.py) and the options in the commands below.

## Plans and estimates

Plan s and MiB give measured values for calls stopping after the resource estimate. No RCS exists for a plan. The remaining times and sizes here are predictions including those made at the start of each actual solve. Peak RAM for a disk run can equal the available ceiling. Min RAM assumes completed factors can move to disk. The undiminished disk forecast assumes no 24-bit packing. A smaller cap can force recompression or a later refusal. A plan can report estimated RAM above the available limit. That solve would be refused.

| Run and GHz | Kind | Legacy | Step | Plan s | Plan MiB | Currents | Predicted s | RAM GB | Min RAM GB | Limit GB | Disk GB | Cap GB |
|:---|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| same-10 | pec | Yes | Plan | 14.57 | 217.0 | 237,204 | 3640.4 | 8.892 | 3.915 | 13.460 | 26.193 | 26.193 |
| other-10 | pec | No | Plan | 18.83 | 255.9 | 300,720 | 5969.4 | 13.354 | 5.611 | 13.354 | 36.948 | 27.700 |
| standard-10 | pec | No | Plan | 30.40 | 361.5 | 436,344 | 13197.4 | 13.239 | 6.519 | 13.239 | 63.386 | 27.700 |
| bulk-10 | pec | No | Plan | 9.42 | 174.8 | 164,148 | 1687.6 | 5.848 | 2.667 | 13.341 | 15.359 | 15.359 |
| skin-10 | loaded | Yes | Plan | 19.51 | 319.9 | 474,408 | 14185.4 | 13.416 | 11.449 | 13.416 | 40.325 | 27.700 |
| economy-10 | loaded | No | Plan | 12.92 | 234.6 | 328,296 | 6471.8 | 9.670 | 6.424 | 13.744 | 23.155 | 23.155 |
| regular-10 | loaded | No | Plan | 31.72 | 451.3 | 730,320 | 34693.1 | 26.978 | 14.840 | 13.744 | 72.241 | 27.700 |
| bevel-3 | layer | No | Plan | 17.62 | 193.4 | 220,848 | 3407.6 | 6.709 | 5.147 | 13.744 | 13.808 | 13.808 |
| bevel-4 | layer | No | Plan | 29.70 | 261.8 | 364,620 | 9652.8 | 11.393 | 7.642 | 13.744 | 27.123 | 27.123 |
| samecorr-10 | pec | Yes | Plan | 13.77 | 215.1 | 237,204 | 3640.4 | 9.399 | 3.915 | 13.744 | 26.193 | 26.193 |
| skincorr-10 | loaded | Yes | Plan | 13.62 | 320.1 | 474,408 | 14207.5 | 13.744 | 11.449 | 13.744 | 40.325 | 27.700 |

## Alerts and refusals

* same-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* other-10 (plan) — Scratch cap below 36.95 GB forecast. Compressed blocks may exceed available storage
* other-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* standard-10 (plan) — Scratch cap below 63.39 GB forecast. Compressed blocks may exceed available storage
* standard-10 (plan) — The estimated factors exceed RAM. Completed blocks can move to disk. Large ranks or dense fallback can still exceed the working budget
* bulk-10 (plan) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* bulk-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* bulk-10 (plan) — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* skin-10 (plan) — Scratch cap below 40.33 GB forecast. Compressed blocks may exceed available storage
* skin-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skin-10 (plan) — The estimated factors exceed RAM. Completed blocks can move to disk. Large ranks or dense fallback can still exceed the working budget
* economy-10 (plan) — Sampled geometry error exceeds 0.08 radians. Refine the mesh
* economy-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* economy-10 (plan) — Custom bulk edge target is coarser than survey. Weak returns can be wrong by tens of dB even with good power balance. Check standard and finer meshes
* regular-10 (plan) — Scratch cap below 72.24 GB forecast. Compressed blocks may exceed available storage
* regular-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* regular-10 (plan) — Estimated 26.98 GB exceeds available budget 13.74 GB
* explicit-10 (plan, 0.27 s, 75.6 MiB) refused. Coating offset is ambiguous at a fold or tip. Draw explicit layer interfaces
* bevel-3 (plan) — Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* bevel-4 (plan) — Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh
* bevel-10 (plan, 1.78 s, 93.3 MiB) refused. About 1,402,207 currents would exceed the surface mesh limit. Check units and frequency
* samecorr-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skincorr-10 (plan) — Scratch cap below 40.33 GB forecast. Compressed blocks may exceed available storage
* skincorr-10 (plan) — Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* skincorr-10 (plan) — The estimated factors exceed RAM. Completed blocks can move to disk. Large ranks or dense fallback can still exceed the working budget

## Reproduce from tools/FULL_WAVE

Use the repository checkout and retain the earlier field CSV files. Make sure scratch is on a volume with enough free space. To rebuild from committed records use the last command without `--collect`.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
(
  python -m checks.large_cases same --ghz 10 --plan || exit
  python -m checks.large_cases other --ghz 10 --plan || exit
  python -m checks.large_cases standard --ghz 10 --plan || exit
  python -m checks.large_cases bulk --ghz 10 --plan || exit
  python -m checks.large_cases skin --ghz 10 --plan || exit
  python -m checks.large_cases economy --ghz 10 --plan || exit
  python -m checks.large_cases regular --ghz 10 --plan || exit
  python -m checks.large_cases explicit --ghz 10 --plan || exit
  python -m checks.large_cases bevel --ghz 3 --plan || exit
  python -m checks.large_cases bevel --ghz 4 --plan || exit
  python -m checks.large_cases bevel --ghz 10 --plan || exit
  python -m checks.large_cases same --ghz 10 --label samecorr --options '{"threads":4,"quality":"survey","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"algorithm":"axial","leaf_size":1280,"factor_tolerance":0.03}' --plan || exit
  python -m checks.large_cases skin --ghz 10 --label skincorr --options '{"threads":4,"quality":"survey","scratch_dir":"scratch","scratch_gb":27.7,"pack_scratch":true,"algorithm":"symmetric","leaf_size":2048,"rank_tolerance":3e-05,"factor_tolerance":0.03}' --plan || exit
) >results/large_plans.jsonl
python -m checks.desktop_report --collect results/large_plans.jsonl
~~~
