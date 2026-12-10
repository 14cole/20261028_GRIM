# Workstation validation for fixed-mesh bistatic Compressed

**Candidate** `3a246338e62650e802fd20676005e8c7ca0a8c6d` (PR 44). The verification branch contains this candidate's product tree. This study was planned after the smaller fixed-mesh and GUI checks. The Linux size forecasts were known when these criteria were written.

## Question

Can an ordinary desktop process solve a multi-frequency bistatic job, retain or export both polarizations, and recover the full incident-by-receiver grid when the workload is appreciable relative to the machine's actual memory? The 32 GB workstation is a deployment target. A hosted run provides evidence for the hardware and grant actually used.

## Measurements and interpretation

- Run Compressed and CPU Dense on the same geometry, mesh, frequencies, incident angles and receiver angles. Use separate processes for the two methods. Recover or reopen outputs on disk, validate every label and both polarizations, and compare the full signed complex fields. Require ordinary quality checks and a maximum complex difference below 1e-8 of Dense peak per polarization for each frequency. Record refusals as well as publications.
- Record the installed/OS-visible RAM, any process or container cap, available RAM before the run, solver grant and forecast, peak process-tree RSS, and actual worker count. Report whether multiple frequencies ran together when the pool was requested. Summed RSS can count shared pages more than once. The solver may decline an allocation even when the OS still has some memory free.
- Report which phase and backend caused the high-water mark. Compare that peak to both the grant and the machine's effective capacity. A conservative forecast close to a grant is evidence about admission. Only a measurement approaching capacity tests physical memory pressure.
- For the deployment target, use a known physical Windows or Linux machine with 32 GB installed and ordinary desktop headroom. Record machine provenance explicitly. A 16 GiB cgroup on a VM, an artificial RAM grant, and a quick CI job each get their own description.
- Single-run elapsed times describe the test. This study does not set a Dense/Compressed switching threshold. Preserve the existing public defaults and release branch while gathering evidence.
