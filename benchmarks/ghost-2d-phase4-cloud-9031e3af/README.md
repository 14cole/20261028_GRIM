# GHOST 2D Phase 4 independent review kit

[Review handoff](REVIEW-HANDOFF.md) · [Engineering report](REPORT.md) · [Reproduction](REPRODUCE.md) · [Complete archive](GHOST-2D-Phase4-cloud-investigation.zip)

The ZIP contains the full 434-file study, including raw results, fixture snapshots, scripts and patches. The adjacent files are extracts for convenient reading. This branch adds evidence only to the study baseline `9031e3af37857db4cd78c330b57722d0f03885a4`. No product sources change here.

From the repository root, use a disposable directory to extract the archive from the Git object. This avoids line-ending changes on checkout.

```bash
git fetch origin benchmarks/ghost-2d-phase4-cloud-9031e3af
review=$(mktemp -d)
git show FETCH_HEAD:benchmarks/ghost-2d-phase4-cloud-9031e3af/GHOST-2D-Phase4-cloud-investigation.zip > "$review/GHOST-2D-Phase4-cloud-investigation.zip"
git show FETCH_HEAD:benchmarks/ghost-2d-phase4-cloud-9031e3af/GHOST-2D-Phase4-cloud-investigation.zip.sha256 > "$review/GHOST-2D-Phase4-cloud-investigation.zip.sha256"
cd "$review"
sha256sum -c GHOST-2D-Phase4-cloud-investigation.zip.sha256
unzip -q GHOST-2D-Phase4-cloud-investigation.zip
sha256sum -c SHA256SUMS
python3 verify.py
```

Apply 01 to a clean baseline for the common control. Compare 01 with 01 plus 02. Keep the SVD alternative separate. Use 01 alone for the coating study. See the handoff for numerical tests and review boundaries.
