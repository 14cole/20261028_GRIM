# Managed Linux OpenBLAS 0.3.34

The conda-forge build completed both large LU factorizations on an AMD EPYC 7763 for the 15 GHz channel. Eleven intermediate complex fields agreed with the archived reference to within 3.61 × 10⁻¹⁵ of peak. This supports qualifying this specific managed package on additional platforms. A single case and a single Linux runner cannot establish general release support.

The forced-Dense product ran from b541b71. The qualification branch contains research code and package locks. The process recorded the provider of the imported SciPy complex LU symbol before solving, and checked its digest, architecture, and thread count. The pinned scientific packages were Python 3.13.18, SciPy 1.17.1, and NumPy 2.4.6. OpenBLAS was conda-forge's LP64 pthreads 0.3.34 build, with Haswell selected on two different physical cores. The loaded DSO SHA-256 was f1424288e9ac125331102c0150b66fbd244560987779552e0e97d5cfd9de572b.

| Public job | Result | Wall | Peak process-tree RSS | Field comparison |
|---|---|---:|---:|---:|
| Forced Dense, certified mesh workflow, both polarizations, 13 GiB requested | Both 23,319-unknown LU calls returned. GHOST then refused the 34,966-unknown fine mesh at its ordinary RAM check. | 2,913 s | 10.19 GiB | All 11 intermediate fields, each over 180 angles, within 3.61 × 10⁻¹⁵ |
| Fixed cubic mesh, TE, 4,228 panels, 13 GiB requested | Published 180 angles, discrete-system quality check passed, residual 2.74 × 10⁻¹⁵ | 130 s | 5.23 GiB | 1.43 × 10⁻¹⁵ |

The fixed field used one mesh. The certified workflow had no final publication because its fine mesh required 18.85 GiB. Equal-field checks compare numerical agreement with the archived jobs on the same meshes.

**Workflow outcome.** The original CI run ended red. Its wrapper matched the literal text `13.00 GiB` in the refusal message. The grant requested was 13 GiB, but the live physical RAM check set an effective limit of 12.85 GiB. Both child processes exited normally. The wrapper’s string comparison stopped it before scoring the intermediate fields. The archived output contains every intermediate field. The offline script checked those untouched outputs against the same 1e-10 field criterion, checked the 13 GiB request, the smaller effective limit, the refused fine system and both 23,319 LU returns. There was one physical run. The conditional path in GHOST and the original hosted check are preserved. [Runner log and immutable commit](https://github.com/14cole/20261028_GRIM/actions/runs/47697647118)

## Package decisions

- **Managed Linux.** Retain the witnessed conda-forge build and hashes as a Linux candidate. Linux x86-64 had one qualifying run on the EPYC 7763. The recorded Linux result only covers that DSO. Linux runs with different kernel families, complete desktop launch, and the physical 32 GB deployment target remain outside this study.
- **SciPy's PyPI wheels.** PyPI SciPy 1.17.1 links its bundled 0.3.30. The latest stable SciPy wheel tested, 1.18.1, links its bundled 0.3.31.dev on Linux, and requires Python 3.12 or newer. The proof in `provenance/` uses a small ordinary LU, resolves the binding from SciPy's extension, and records library digests. Adding a standalone BLAS package to requirements does not relink a previously installed SciPy wheel.
- **Redistributor's wheel overlay.** The separate research overlay uses the LP64 SciPy-prefixed library from the Python package scipy-openblas32==0.3.34.0.0. Its Linux DSO has SHA-256 b2dfe24b9aa11cf1d1cec8edbca9423b50cfd186b486d59dd4efe45826261a98. The numerical job in this report did not load it. Keep private wheel replacement out of production. Upstream SciPy's release build supports vendoring an exact scipy-openblas32 build through its build scripts if a normally repaired SciPy wheel becomes necessary. [SciPy v1.17.1 OpenBLAS pin](https://github.com/scipy/scipy/blob/v1.17.1/requirements/openblas.txt) · [SciPy release wheel script](https://github.com/scipy/scipy/blob/v1.17.1/tools/wheels/cibw_before_build_linux.sh)
- **Windows.** The package solver resolves the published win-64 builds, and the archived desktop environments retain each original application pin at Python 3.11 and 3.13. Windows binaries require their own numerical qualification. The established Windows launchers directly select the repo's .venv. A shipping decision would need to explicitly select the managed environment.

## Reproduce the evidence score

Run `python verify_archive.py` from this report's directory with NumPy installed. The script checks SHA-256 of the unaltered 56,037-byte runner artifact and compares all angles from `results/fields.zip` to `reference/`. Full provider, angle-error and timing records are in `results/summary.json`. Artifact SHA-256 is dfd81cf965509a1d7dbc3bfdf9fda0f12d273e4fd35a96ae02aaed64b78c2b07.

The workflow at 94fc9cd retains the original Linux process configuration. The desktop locks are evidence of dependency resolution only. No product files have changed.
