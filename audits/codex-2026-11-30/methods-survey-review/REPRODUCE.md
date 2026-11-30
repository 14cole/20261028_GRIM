# Reproducing the 0914b0a independent review

The Git branch has browsable reports, scripts and selected score files. Download and extract `EVIDENCE.zip` into a new directory. It includes the raw complex arrays, literal inputs, receipts, scripts, refusals, and a snapshot of the four required Claude audit directories from 0914b0a. Only the two shipping trees are external dependencies for fresh production solves. The score-only checks use archived data and NumPy/SciPy. Sections inside the reports refer to paths in the extraction. Some verifiers rewrite their score JSON. Verify the checksum manifest **before** replaying any runs.

```sh
sha256sum -c EVIDENCE-SHA256SUMS > /tmp/ghost-methods-checked.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export CLAUDE_ROOT="$PWD/claude"
export SURVEY="$CLAUDE_ROOT/audits/claude-2026-11-30/methods-survey"
python verify_review.py
python rawaudit/rescore.py
python references/finalize.py "$SURVEY/results/jobs"
(cd modes && python score.py)
python probefree/verify.py
python slot/score.py
python slot/verify.py
python agreement/exact_witness.py
python tipsize/score.py
python current/verify_offset.py
python junction/witness.py score
python cost/score.py
```

In a local checkout of 14cole/20261028_GRIM, ensure these full commits are available. Use the extraction directory below as RESEARCH. An ordinary Git checkout allows you to get the baseline and current source trees by exporting the original files. The experiments run on Linux; most require NumPy and SciPy plus the repository's shipping requirements and native shared libraries.

```sh
mkdir -p "$RESEARCH/baseline" "$RESEARCH/current_src"
git archive 0ebf02758a37f65237cc5fbadea7dda5f31b1892 tools GRIM_Backend requirements.txt | tar xf - -C "$RESEARCH/baseline"
git archive 394f7826bd80e69c71cd0d749424bcf45331c0be tools GRIM_Backend requirements.txt | tar xf - -C "$RESEARCH/current_src"
cd "$RESEARCH"
export GRIM_ROOT="$PWD/baseline"
export CLAUDE_TREE="$PWD/claude" CLAUDE_ROOT="$PWD/claude"
export SURVEY="$CLAUDE_ROOT/audits/claude-2026-11-30/methods-survey"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python rawaudit/replay_jobs.py
python checks/circle.py
python junction/witness.py "$GRIM_ROOT" contrast 3 .0011 6
python current/job.py "$PWD/current_src" current_src 4 standard40
GRIM_ROOT="$PWD/current_src" python agreement/solve.py s slot-0.5 .2 4.15 95 0 current/offset/standard95 --shipping-standard
GRIM_ROOT="$PWD/current_src" python agreement/solve.py s slot-0.5 .2 4.15 95 0 current/offset/strict95
```

The component reports document the complete sweeps. The source snapshot in the ZIP is for reproducibility; study credit and original reference provenance remain with the originating audits. Current main adds the P1 near-quadrature fix and UI/documentation over the survey baseline. The research branch builds on the previous evidence commit bbbccc0; neither its comparison sources nor the experiments constitute production changes.

The review host was Linux 6.18.57 on Xeon Platinum 8573C, Python 3.12.14, four CPU equivalents and a 16 GiB cgroup memory cap. Its reference and research workers recorded wall and peak RSS. Numerical environments included NumPy/SciPy 2.4.6/1.17.1 (release pins) and 2.3.5/1.17.0. Most jobs used one numerical thread, with separate studies sharing the host. The four-table timings are from Claude's original two-thread jobs. Some of the reported timings begin at job entry rather than operating-system process launch. Use the study-specific definitions. Windows and a physical 32 GB desktop remain untested for this review.
