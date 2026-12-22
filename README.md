# GHOST 2D · Standalone shared-sheet memory comparison

[Source experiment](https://github.com/14cole/20261028_GRIM/blob/26237556b2afaa3a93b0e29215744b52ff7bbb63/README.md) · [Shared queries](https://github.com/14cole/20261028_GRIM/blob/0f802f6c6c865bfead62ea69cb7e576017724836/candidates.py) · [Pinned main](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4)

This portable comparison isolates the memory change from the radial kernel. All arms use the same unmodified native libraries from main. It does not reproduce the absolute time of the earlier combined Linux experiment. No compiler, installation, service, session automation or frequency workers are needed. Run one process at a time using a trusted Python environment that already runs GHOST.

## Safety and scope

Review these files locally. Use a clean LF export with checkout conversion disabled at the full main revision above. Verify the full source and native manifests independently. The runner also checks nine key files against [pins.json](pins.json). Never substitute a product worktree, change machine settings, disable a guard, use optimized Python, or reuse an interrupted output directory. Run with the existing CPU and resource safeguards and an empty GHOST override environment. Keep the calling session, scratch, evidence and timings isolated from any other campaign. Preserve failures. If interrupted leave all earlier captures intact, complete a fresh matched set separately. The harness has no external actions.

## Small audit

Start in this kit's directory. Set G to the absolute exported tools/GHOST path and OUT to a fresh private scratch directory outside both trees. These are PowerShell examples using an existing Python executable. Each invocation is a single measured process. No manifest or board entry is executed.

~~~powershell
foreach ($case in 'ramp','strips','fansmall','loose') {
    foreach ($arm in 'stock','paired','light','dense') {
        python -I -B measure.py $G $OUT $case $arm --threads 1
        if ($LASTEXITCODE -ne 0) { throw 'Preserve the failed set and stop' }
    }
}
python -I -B check.py $OUT --threads 1
if ($LASTEXITCODE -ne 0) { throw 'Audit failed' }
python -I -B test_check.py $OUT
if ($LASTEXITCODE -ne 0) { throw 'Report checker failure' }
~~~

If the assignment covers four workers, repeat the measurements and checker with 4 in both places. The checker tests themselves use workers1. The two thread budgets use distinct subdirectories. Use one worker for the first pass. Stop on failure. The four scenes include variable impedance, bent strips, three disjoint sheets and a control that includes a body. The stock arm assembles separately. Paired shares assembly. Light shares assembly with shorter array lifetimes and delayed endpoint restoration. Dense uses all the original right-hand sides and checks every compressed solution against the full same-mesh matrix on every row. Each solve has 361 angles, VV and HH.

Require 1e-12 physical and equilibrated backward error, 1e-10 peak-normalized complex field agreement, unchanged checks and all 722 columns. The checker also requires identical paired and light fields, solutions and operator counts on the same installation. Investigate any discrepancy. Keep all records and identify failed controls before proceeding.

## Timed comparison

Run the following only for the size and budgets released by orchestration. No dense LU on the large inputs. Allow the existing planner to reject a case. Do not increase the cap or rerun a failing arm. The 15,220-unknown cards case uses two warped strips. The optional fan case uses 29,937 unknowns and three disjoint strips. In fan the planner must actually admit compressed pairing.

~~~powershell
foreach ($j in 1,2,3) {
    $arms = @('paired','light')
    if ($j -eq 2) { $arms = @('light','paired') }
    foreach ($arm in $arms) {
        python -I -B measure.py $G $OUT cards $arm --threads 1 --round $j
        if ($LASTEXITCODE -ne 0) { throw 'Preserve the failed pair and stop' }
    }
}
python -I -B check.py $OUT --threads 1 --timing cards
if ($LASTEXITCODE -ne 0) { throw 'Comparison failed' }
~~~

Report all matched observations, medians of within-pair percent changes, ranges, process elapsed time as well as solver seconds, assembly, factorization, condition estimate, retries if observed, peak working set, peak process commit, available system headroom, ranks, queries and retained bytes per polarization. Process commit is the Windows PeakPagefileUsage counter. Linux uses peak RSS and leaves commit empty. Do not pool operating systems, budget settings or captures with different backend paths. The timing comparison checks field hashes and solver statistics, without a large dense reference. Keep large solution arrays local. Publish only sanitized summaries and portable commands on a new evidence branch if authorized. Do not upload personal paths or environment dumps.

## Source lineage

[Original probe](https://github.com/14cole/20261028_GRIM/tree/70192d4c196c2fefe194e7c378101eab000f526c) supplies the fixed geometry templates and reference capture. The scaled strips come from [large shape definitions](https://github.com/14cole/20261028_GRIM/blob/9ba067122cd18a3858227f4a546b7530c8423b4a/large.py). The fan and paired assembly use [G2D-0054](https://github.com/14cole/20261028_GRIM/tree/0f802f6c6c865bfead62ea69cb7e576017724836). The light path uses [G2D-0056](https://github.com/14cole/20261028_GRIM/blob/26237556b2afaa3a93b0e29215744b52ff7bbb63/memory.py). This kit contains the Python implementations needed for these arms. It never imports the research radial library. It requires the existing trusted solver checkout.

The small controls and six checker tests passed on Linux before publication. Native Windows memory and timing remain to be verified by the desktop owner. No product change or integration decision follows from publishing this kit.
