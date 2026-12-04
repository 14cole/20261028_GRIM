# PR 31 archived-data cross-check

The independent review is at `e4343b6` on `claude/stoic-johnson-3i6k4f`. The Codex evidence is at `111f88b` on `codex/ghost-dense-reprice-validation-2026-12-04`. Both are in `14cole/20261028_GRIM`. This analysis uses stored fields and process measurements from those commits.

```sh
python fetch.py sources
python verify.py sources > verified.json
```

The download requires authenticated GitHub CLI read access to the repository. The verification requires Python and NumPy. The downloader checks the Git object ID of each of 49 input files. The verifier checks all 697 data entries against the SHA-256 manifest inside the Codex ZIP, the manifest member count and the ZIP's complete SHA-256 against ARCHIVE.json.

For each recovered field the score is the maximum absolute complex difference over 180 angles divided by the largest absolute reference field in the same polarization. The 382 and 383 GHz arrays in Claude's two-frequency job are stored concatenated with a frequency column. Its published score.py skips comparisons when array shapes differ. The verifier selects the 180 entries for 382 GHz explicitly and compares them against the funded 382 GHz reference. Both polarizations are bit-identical. The archive contains 180 samples per polarization at 383 GHz as well, with no separate 383 GHz Dense field for comparison among these inputs.

The published Codex ZIP holds the two Linux release runs under `memory/release/release-4.00/` and `memory/release/release-5.25/`. Each includes `case.json`, `case.rss.csv.gz`, `case.events.jsonl`, and the external time/peak record. The 5.25 GiB run also includes `case.npz`. The 4.00 GiB run refused and has no output field. The process-tree peaks derived from the sampling logs are 3.627136 and 4.985924 GiB. The independent runs measured 3.637119 and 5.080296 GiB. At 5.25 GiB the two hosts' fields differ by 6.60e-16 TE and 1.81e-14 TM.

Claude's three unsuccessful 5.25 GiB pentagon runs exceeded the grant on the ordinary path. The original Dense refusal appears in the two instrumented runs' trace and is absent from their public error, progress and diagnostic records. Its cause on the uninstrumented run is not independently identifiable from the saved record.
