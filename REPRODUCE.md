# Reproducing the experiments

Read the scripts before use. Work in disposable directories outside any active review, checkout or benchmark. No workflow or automation is required. Results require independent confirmation before integration.

## Inspect the published evidence

From a clean checkout of this evidence branch on Linux, run the following offline checks.

```bash
sha256sum --check --quiet SHA256SUMS.txt
python3 -IB verify.py
```

The verifier checks the publication hashes and the recorded outcomes, including the original and recovered fields by digest. It does not solve a system. Hashes establish equality with the inventory in the pinned revision.

## Pinned inputs

* [Base source](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) · pristine with shipped binaries.
* [Kit K](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5) · correction.patch then consistency.patch. Also supplies src/sample.py, src/series.py, src/validate.py and the common options and mesh definitions. The dense references and observer use pristine source.
* [Kit T](https://github.com/14cole/20261028_GRIM/tree/ab7a27b0d47091e4bdc805cd0685addfe98812c3) · scripts/live.py and the earlier guard.patch, for G2D-0031 comparison only. Never stack guard.patch with stream.patch.
* [Prior local repair and accounting model](https://github.com/14cole/20261028_GRIM/tree/bf8455f9c3c1191b3c95b93077433de415e40120) · historical reference. No edits to the earlier scripts.
* Current stream delta SHA-256 `2b27e93e2183047648026893974b8b7326c02bb9fff05932b329f65c037ebc92`.

## Linux rerun

Use a repository containing the first three commits, a Python 3.13 interpreter with NumPy 2.4.6 and SciPy 1.17.1 plus the usual GHOST dependencies, and executable scratch with enough free space for disposable source trees, dense audit matrices and spools. The recorded system had four cores, a 16 GiB memory limit and RAM-backed temporary storage. Set REPO, P and TMPDIR to absolute paths. Start at this evidence root. The following writes only to fresh scratch and avoids changing the published raw records.

```bash
set -eu
export P REPO TMPDIR PYTHONDONTWRITEBYTECODE=1
export R=$(mktemp -d)
export K="$R/kit" T="$R/prevkit" D="$R/new"
mkdir -p "$K" "$T" "$D/raw"
cp -r scripts stream.patch "$D/"
git -C "$REPO" archive 28d992dca921b9c410da1d1e752b0ca97413f6f5 | tar xf - -C "$K"
git -C "$REPO" archive ab7a27b0d47091e4bdc805cd0685addfe98812c3 | tar xf - -C "$T"
cd "$K"
source src/prepare.sh
export B="$BASE" X
source src/env.sh "$B"
bash "$D/scripts/stream.sh"
bash "$D/scripts/audits.sh"
bash "$D/scripts/extra.sh"
bash "$D/scripts/timing.sh"
"$P" -B "$D/scripts/observer_checks.py" "$D/raw/observer.json"
bash "$D/scripts/observe.sh"
```

Kit K's preparation verifies and regenerates its overlays. The stream script makes two extra scratch copies, checks the generated delta, prints suite results and then runs both guards, cold/restart checks and clean timing. The published unit.txt and target.txt are the four-line test summaries. Capture those independently if verifying a fresh rerun. External timings can vary. Use versioned outputs and new scratch for any rerun. The Windows entry procedure is in [WINDOWS.md](WINDOWS.md). No automated desktop run is requested.

**Methods.** The 0032 comparison fits using the pre-existing weighted experiment. The descriptor seed controls independent validation, not the fitting seed. The original sample monitor runs in the standard assembly path. The challenge instrumentation mutates factors before the worker checksum, only in one single-threaded interpreter. The two-target implementation accounts for the shared storage ceiling while checking each target independently. No changes to the 1e-11 release limit. The synthetic challenge is designed to skip calibration. No intervening post-checksum change is allowed. The direct comparison arm lets the normal solver handle rejection through tiled fallback. In numerical audits the driver records the result of the quality gate even if the driver could return a failing result. The offline verifier requires passing gates. Observations include host-specific wall time and peak RSS. Store only digests and compact summaries, never full solutions.

**Development notes.** The first harness rejected paired assembly as out of scope. The regional solver pairs by construction, so the harness was extended to shared accounting before running the comparison. The observer simulation originally used unsuitable mock owner objects. All affected cases were rerun with corrected fixtures. Linux temporary files were used only for copies and reference matrices. No other agent's branch, pending runs or solver defaults were edited.
