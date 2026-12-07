# Windows and Linux checks following the independent review

The complete GHOST test suite passed on both GitHub-hosted platforms at product commit `b9217b65e4610d57e215a97a8a5c9b28d1a99094`. Each job checked out that commit, printed the revision, installed the pinned requirements for Python 3.11, and ran unittest discovery on the shipped code and libraries. The two new tests appear by name and pass in both job transcripts.

| Runner | Tests passed | Test time | Job |
|---|---:|---:|---|
| Ubuntu 24.04 x64 | 128 | 9.925 s | [Linux log](https://github.com/14cole/20261028_GRIM/actions/runs/47733895979/job/146349323954) |
| Windows Server 2025 x64 | 128 | 13.331 s | [Windows log](https://github.com/14cole/20261028_GRIM/actions/runs/47733895979/job/146349323625) |

The regression tests cover admission of the same refined mesh at two funded worker grants and joint scheduling of a scratch-backed Dense worker with a worker eligible for the second matrix. These suite times measure CI execution. The physical sweep timings and complex-field comparisons are separate experiments. A physical 32 GB desktop was outside this hosted run.

The evidence workflow at `7e46ea71e5c24e9b67c5a9c9b23aa51167257b86` produced the passing run. An earlier workflow declaration had an unquoted YAML colon, so GitHub ended it before starting a job. The rerun used the same product commit. [Passing workflow](https://github.com/14cole/20261028_GRIM/actions/runs/47733895979)

The archive contains the full unit-test step output from both jobs, the workflow and job metadata, and SHA-256 digests of the enclosed records. Archive SHA-256 is `dc7a109944e232d97075220a60e1248a650aaa2c14da7c6ebbce960806f0c4da`. [CI transcripts](PR34_REVIEW_CI.zip)
