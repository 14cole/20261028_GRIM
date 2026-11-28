# GHOST RAM branch on a 32 GB Windows desktop

**Desktop performance and capacity are open.** On 28 November 2026 this task exposed one x86-64 Linux machine with a 16 GiB cgroup. GitHub's read-only repository workflows endpoint returned zero registered workflows. Listing self-hosted runners returned HTTP 403 (“Resource not accessible by integration”), so organization runner availability and hardware are unknown. The repository connector returned zero pull-request workflow runs for the released commit. A hosted Windows runner with another RAM capacity would answer a basic compatibility question; reproducing a workstation's commit, working-set and disk behavior requires the intended machine.

`desktop_ram.py` makes the comparisons below. Existing RAM-branch code, input and settings are identical between each optional batching prototype and its RAM control. Each solve runs in a fresh Python process. No result or factor is shared between runs.

| Report name | Sources and purpose |
|---|---|
| `ram_vs_released` | The integrated RAM branch versus shipped `f6e43cf`. Qualifies the RHS/projection and bounded Dense norm changes. |
| `guarded_vs_ram` | Same RAM candidate with only the guarded retained-matrix patch, compared to the RAM candidate. Windows grants zero new physical page credit in this arm. |
| `late_lu_vs_ram` | Same RAM candidate with only the post-factorization batching patch, compared to the RAM candidate. This arm can widen an admitted one-column disk batch after LU if fresh physical and commit headroom and the original peak forecast permit it. |

The included guarded and post-LU patches are separate trials. Both were applied to clean copies of the integrated RAM tree and ran through public GRIM export. The driver checks 15 source fingerprints per arm, including all implementation changes, before starting. The earlier `WINDOWS_QUALIFICATION.zip` at research commit `84b7751` checks sources against `f6e43cf` and its two unintegrated variants. Use this new runner for comparisons involving the RAM branch.

## Prepare a native run

Use the existing 64-bit Python environment that runs the repository solver on Windows, including NumPy, SciPy and psutil. Extract this replay kit and run the following from the existing repository checkout. Use new directories for the worktrees and each output. Record the machine's actual usable physical RAM, input units, page-file policy, temporary volume, free scratch space, and foreground/background workload. The runner records the OS, architecture, Python pointer width, observed physical bytes and commit counters. A 32-bit Python run is rejected. An ordinary 32 GB workstation may expose fewer than exactly 32 GiB of usable RAM.

```powershell
$kit = 'C:\path\to\extracted\windows'
$driver = Join-Path $kit 'desktop_ram.py'
$released = 'f6e43cff0263562bfc36e96abc29061ee6ede780'
$ramCommit = 'fd73eb9dfc51f7397d8b809b912cf538a0efa3a3'
git fetch origin $released $ramCommit
git -c core.autocrlf=false worktree add --detach ..\ghost-released $released
git -c core.autocrlf=false worktree add --detach ..\ghost-ram $ramCommit
git -c core.autocrlf=false worktree add --detach ..\ghost-ram-guard $ramCommit
git -c core.autocrlf=false worktree add --detach ..\ghost-ram-late $ramCommit
$guard = Join-Path $kit 'guarded-vs-f6e43cf.patch'
$late = Join-Path $kit 'late-lu-vs-f6e43cf.patch'
git -C ..\ghost-ram-guard apply --check $guard
git -C ..\ghost-ram-guard apply --whitespace=nowarn $guard
git -C ..\ghost-ram-late apply --check $late
git -C ..\ghost-ram-late apply --whitespace=nowarn $late
Get-CimInstance Win32_PageFileUsage | ConvertTo-Json | Out-File ..\desktop-pagefile.json
```

For the small control, the built-in fixture is two coated conductors, coordinates in metres. Check the public GRIM exports and source fingerprints first.

```powershell
python $driver ..\ghost-released ..\ghost-ram ..\dense-smoke --guarded ..\ghost-ram-guard --late-lu ..\ghost-ram-late --backend dense --residual-storage disk --condition smoke --angles 360 --sides 128 --ghz 2 --threads 1 --repeats 1
```

The integrated commit is `fd73eb9dfc51f7397d8b809b912cf538a0efa3a3` on `codex/ghost-dense-ram-review-2026-11-28`. For the desktop decision, use a representative mixed PEC/dielectric geometry with its normal material CSVs. Choose the file's actual units. One fixed mesh matches the number of algebraic unknowns across implementations. Automatic here means actual GHOST backend selection and automatic RHS compression on that mesh. The runner does not perform a mesh-convergence search or claim a certified solution.

```powershell
$model = 'C:\models\representative.geo'
python $driver ..\ghost-released ..\ghost-ram ..\auto-normal --backend automatic --condition normal --geometry $model --units inches --ghz 15 --angles 180 360
python $driver ..\ghost-released ..\ghost-ram ..\dense-normal --backend dense --condition normal --late-lu ..\ghost-ram-late --guarded ..\ghost-ram-guard --geometry $model --units inches --ghz 15 --angles 180 360
```

The primary pending comparison is RAM versus RAM plus post-LU batching. To spend the large-job budget on those two arms only, omit the guard and skip the historical solve. The first positional checkout is retained for command compatibility.
    
```powershell
python $driver ..\ghost-released ..\ghost-ram ..\late-normal --batching-only --backend dense --late-lu ..\ghost-ram-late --condition normal --geometry $model --units inches --ghz 15 --angles 180 360
```

Repeat this matched two-arm command with a new results directory and `--condition pressure` under a documented, stable, representative lower-headroom workload. The label imposes no artificial RAM limit. For a specific disk bottleneck, repeat with `--residual-storage disk` and report the forced-storage result separately. The normal Dense comparison selects its residual storage automatically, with RHS compression disabled to isolate actual column batching. When Automatic picks Compressed, its end-to-end result remains representative of the default choice. A forced Dense trial measures the explicit override on that job. The default two repetitions reverse order. For four arms and two angle counts this is 16 fresh processes per condition.

## Interpret a result

- Inspect `host.json` and each arm's `result.json` and `summary.json`. Confirm the physical target, geometry hash and CSV hashes, thread count, frequency, unknowns, requested and recorded backend, residual storage and quality gate.
- Check `observed_sweep_batches` for actual per-factor RHS widths, including the final partial batch. The driver retains a weak reference per factor to avoid holding its matrix in memory. The standard two-factor geometry executes TE followed by TM. Tiny analytical cases can have zero factored systems. Timing improvement requires comparable jobs, real lower headroom, and reproducibility in both execution orders. If the second polarization already used broad batches on both branches, that pair measures ordinary headroom.
- The process peak working-set and peak-pagefile counters are Windows kernel high-water marks. Peak pagefile usage here measures peak process commit charge. Sampled available physical memory and system commit limit minus current commit describe different constraints. The disk device counter includes other programs. Process read transfer includes cached transfers. Sampling is approximately every quarter second. A refusal, missing required native counter, export failure, or out-of-tolerance field comparison gives a nonzero exit. Examine the recorded cause before interpreting capacity or time.
- Every successful solve writes a GRIM file and reopens it to verify the actual complex samples and axes bit-for-bit against the public return. The discrete solver check must pass, all arrays must be finite, and all requested dimensions and signed incident directions must agree. The default cross-arm check permits maximum absolute complex difference up to `1e-8` times the reference channel peak. Customize `--field-rtol` and `--field-atol` if the application needs other field criteria, documenting their values before measurements. This threshold is for cross-implementation regression. Mesh accuracy and geometry fidelity require their own assessment.

## Checks in this kit

The RAM production tree used here was `fff5836f6842abf026a34c1cb499814ef186d1ce`. The four-arm Linux smoke test at 2 GHz ran both polarizations and 360 angles on the same 720-unknown two-body fixture. Every arm used actual disk-backed Dense factors and issued batches of 256 and 104 in both polarizations. The second Linux control used Automatic with 180 signed angles on a separate 384-unknown single dielectric and loaded a magnetic dielectric CSV from a user-supplied geometry in inches. Both versions selected CPU Dense and an in-memory residual. A third control exercised the exact two-arm decision command for RAM versus RAM plus post-LU on that dielectric with disk residuals. Both versions completed the 180-direction solve with a disk spool and exactly matching fields. All eight solves passed their quality gates. In all 4,320 exported amplitudes the files matched their solver returns; fields, angles, frequencies and residual columns were byte-identical between applicable arms. The maximum stored residual was 2.97 × 10⁻¹³. These are dispatch, numerical and input-handling controls on Linux with ample headroom. `python verify.py` independently recomputes the bundled comparisons from the raw files.
