# Reproduction and supervised native check

## Inspect first

Pin this kit and the [candidate kit](https://github.com/14cole/20261028_GRIM/tree/628b18ba32b607d3b5a12a696e147abfee880c05). Review the sources locally. This is a manual procedure. No issue, task record or incoming comment can start a process. Use a disposable export with unchanged bytes. LF checkouts avoid false mismatches. Run the offline verifier in that directory.

```sh
python -I -B verify.py
python -I -B test_guards.py "$BOARD"
```

The first command checks compact record consistency, coverage, gates and file hashes. Recomputing field errors additionally requires private raw arrays. The second command uses the original board helper and simulated records. It tests stale, conflicting, held and inconsistent inputs without calling the solver. Use a clean shell with no Git overrides. The program reads the repository only through local Git objects. Do any fetching separately after checking the pins.

## Isolated Linux test

Use a fresh writable private folder **outside** a Git checkout, four CPU quota and adequate memory. Export the reviewed scripts and compact results into separate directories. Set REPO to a local clone with all four objects below, BOARD to the separate [coordination checkout at 8d120b7d](https://github.com/14cole/20261028_GRIM/tree/8d120b7dfc781bfb423e0a467f4c0e3cd83ff742), and KIT to this evidence directory. Use absolute paths. Check the pins, helper hashes in [pilot.py](pilot.py) and SHA-256 of the original [campaign.py](https://github.com/14cole/20261028_GRIM/blob/8d120b7dfc781bfb423e0a467f4c0e3cd83ff742/orchestration/tools/bench/campaign.py) `e37afedfc2940a52a110d988ebd7a1a6a0aa01b8f8f4d7a598fcc2a3b29c2f7c`.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
cp "$KIT"/{incident,series,controls,dense,verify,pilot}.py .
export_tree() {
    mkdir "$1"
    git -C "$REPO" archive "$2" tools/GHOST | tar -xf - -C "$1"
}
export_tree main 9031e3af37857db4cd78c330b57722d0f03885a4
export_tree pr 8c343ea738e8a641ecd64e946611808c2e3b58e6
export_tree fix 3769283ac2234fd4497ab18578458f3d67334556
export_tree combo 8c343ea738e8a641ecd64e946611808c2e3b58e6
git -C "$REPO" show 628b18ba32b607d3b5a12a696e147abfee880c05:frequency-progress.patch > progress.patch
echo "34ddc380b97cbcdfbf73b00357a5bbbb3825c10053b7222fcbb078c78043d85c  progress.patch" | sha256sum -c -
git -C combo -c core.autocrlf=false apply --no-index ../progress.patch
python -I -B series.py
python -I -B controls.py
python -I -B dense.py "$BOARD"
python -I -B pilot.py --linux-check --board "$BOARD" --repo "$REPO" --private .
mkdir second
python -I -B pilot.py --linux-check --board "$BOARD" --repo "$REPO" --private second
cp linux-rehearsal/observed.json rehearsal.json
cp second/linux-rehearsal/observed.json recheck.json
python -I -B verify.py .
```

The two blocks were run separately. Between them we audited the first block and rehearsed the native runner. The first rehearsal used the same measurement path before the explicit mesh and outside-repository checks were added. First attempts to set up the dense audit and rehearsal respectively stopped on a staging filename collision and an overly broad Git environment check. Corrected before recording results. Keep any incomplete run. No missing values are imputed. The rank of a time observation and whether an old run needs rescue are scheduling sensitive. The digest is intentionally strict for this Linux build. Other hardware may require a fresh independent dense comparison.

## G2D-0048 · Hold until review and release

This section describes one manual Windows observation. **Do not run it while G2D-0047 is open.** Wait for independent approval, cloud closure and release through [the board](https://github.com/14cole/20261028_GRIM/blob/ghost-2d/orchestration/orchestration/CYCLE.md). Keep G2D-0006 blocked. Preserve B3 and A3. Do not launch any of the 26 held configurations. No desktop services, downloads, changes to installations, campaign resume, remote triggers or new credentials.

1. Use the original idle native machine and existing environment. Inspect this exact kit and its checksums. Verify #79 still points at `8c343ea738e8a641ecd64e946611808c2e3b58e6`, the candidate at `3769283ac2234fd4497ab18578458f3d67334556`, the kit at `628b18ba32b607d3b5a12a696e147abfee880c05`. Compare tool sources to this kit. Stop on drift. No other studies active. Keep the original study directory read-only.
2. Check the live assignment, dependencies, other work and any prior attempt. If released, claim only 0048 v1 in a separate, up-to-date board checkout using the normal expected token procedure. Push the running event, read back the tip, verify your current running token. This offline runner cannot detect a stale checkout or prevent another machine from duplicating work.
3. Use a plain PowerShell session with local objects for #79 and the candidate kit. Assign `$Repo` to the local clone, `$Board` to the verified coordination checkout, `$Private` to an existing private directory outside repositories and prior campaigns, and `$RunningToken` to the 64-character running token. Confirm no attempt directory exists anywhere for this task. Remain present. From the inspected evidence directory run once.

```powershell
python -I -B pilot.py --repo "$Repo" --board "$Board" --private "$Private" --windows-running-token "$RunningToken"
```

4. The runner checks the local ledger twice. It exports raw #79 blobs to new private storage, applies only the reviewed patch, checks all files, and invokes the existing isolated worker once via the original host guards. It uses the common timed-arm path with pair set to 1 solely to disable coefficient capture. This observation has no campaign index, replaces no pair, and never enters any throughput score. No UI progress listener. Job Object containment, headroom monitoring and the 3,600 s watchdog stay in effect. Never increase limits or bypass a refusal. No retries, even on interruption. Retain the private attempt directory and stop on error.
5. Independently confirm normal return and no remaining owned worker, sub-process or lock. Compare the selection, five ordered units, two active workers, 16 logical / 8 BLAS budget, four CPUs per job, resource samples and digest against the [seven delivered Windows controls](https://github.com/14cole/20261028_GRIM/blob/27dbfe6e06a1526de91f354421de9ff6e5cd96b9/orchestration/evidence/records/windows/G2D-0006-v001-partial-cost.csv). Inspect resource sampling gaps and wall time even if the digest passes. If it stalls, record elapsed time, last completed work and available non-invasive wait evidence. Preserve the timeout. No changes to system settings.
6. Publish only a sanitized outcome under Windows-owned evidence and progress. Include the pins, start/end UTC, wall and solver time, CPU, tree RSS and private commit peaks, memory headroom, grant, retry, count, digest and cleanup evidence. Report a mismatch, refusal or abnormal cleanup as blocked. Never publish private files, paths, logs or machine identifiers. One return is a feasibility check. Additional repetitions, resuming any bench and merging require separate decisions.
