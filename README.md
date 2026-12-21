# GHOST 2D · Recovery integrity and unsampled equations

Cloud research, 21 December 2026. Standalone evidence. No production change. See [G2D-0027](G2D-0027-v001-integrity.md) for buffered and streamed solves, interruption and resume. See [G2D-0028](G2D-0028-v001-sampling.md) for the separate all-row HH audit. The extra [research patch](guard.patch) belongs only to 0027. It applies on top of both overlays in [the prior kit](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5).

**Recommendation.** Evaluate the narrower change limit and explicit discard messages independently. Do not change the shipping solver or accuracy policy. Replay protects consistency once a rebuild occurs. A single wrong equation can escape validation and never trigger a rebuild.

## Verification

Read the local files before use. The standard-library offline check below hashes the inventory, rebuilds both CSVs in a temporary directory, asserts the transition and restart outcomes, and compares the timed field hashes to the dense-reference audits. It does not re-solve a problem. The manifest checks file equality, not authorship. Use the immutable Git revision to establish provenance.

```bash
python3 -IB verify.py
```

[Observations](observations) are compact JSON for the original research overlay, bounded replay and separate measurements. Initial invalid diagnostic RSS readings are omitted. In the base observations, only the records named with suffix .json.gz refer to the P3 HH study. In those records, stats is the all-row comparison and hit counts are row coverage on a frozen solution. Inspection of the field and ordered-grid digests checks exact equality. The CSVs round scalars for presentation.

## Reproduce in isolated working copies

Use a clean checkout of the main source at 9031e3af37857db4cd78c330b57722d0f03885a4, a separate copy of the prior kit at 28d992dca921b9c410da1d1e752b0ca97413f6f5 and a copy of this evidence tree. Use the Linux dependencies described in the prior kit. P is an absolute path to the Python interpreter, REPO is the main repository root, K is the prior kit root and E is this evidence root. Use fresh scratch directories per campaign, with at least 4 GiB of free scratch and sufficient memory for four processes. Use one local trusted interactive shell. No software or network setup is part of the scripts.

```bash
export P REPO K E
export R=$(mktemp -d)
export D=$(mktemp -d)
cp "$E"/scripts/* "$D/"
cd "$K"
source src/prepare.sh
source src/env.sh "$X"
bash "$D/original.sh"
bash "$D/guard.sh"
cmp "$D/guard.patch" "$E/guard.patch"
bash "$D/benchrun.sh"
bash "$D/diag.sh"
bash "$D/hhfollow.sh"
cd "$D"
"$P" -B pack27.py
"$P" -B pack28.py
```

If the prior kit's prepare script needs to re-create an input tree, use an empty directory and verify the two patch digests before solving. The unmodified correction and consistency patch SHA-256 values are adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c and a94549c1289ff78cd7662ae2b45c6a37f75bea83d45c29db288b45a23b815db9. The guard generator checks the original fields.py digest. The published replay measurements ran with four concurrent process groups during correctness checks only. The original-tree reproduction orders these groups serially for easier inspection. Audit and timing parts of benchrun.sh were run separately, with timing after the test suite ended. The reported timings are serial fresh processes. Do not compare absolute time on a different host. The HH driver uses the same formulas throughout, with a separate RSS variable in the published reproduction. Timing and host-dependent hashes in new measurements can differ. Scratch directories belong to the operator and may be removed after verification.

## Review priorities

* Check the original and amended guard on changes in the first two batches, a delayed change during replay and skipped versions. The second change is a synthetic counter transition. The ordinary inverse only permits one rebuild.
* Confirm that a consumer sees a discard signal and that no rejected frequency is committed. Challenge automatic retries, exception chains, real cancellation and application exports. Reopened recovery folders expose completed frequencies. The reusable checkpoint API separately skips existing entries.
* For the P3 coating independently evaluate the all-row physical residual and its two contributions. Do not use any row or angle discovered by the dense audit for selection. Check other meshes before proposing an adaptive policy.
* Leave the Windows study, earlier branches, defaults and numerical thresholds unchanged.
