# Reproduce G2D-0052

## Offline check

Run `python3 -I -B verify.py` in a fresh copy of this evidence branch. This checks the inventory, digests, sample-to-excitation correspondence, counts, recorded residuals, field changes, continuous reference convergence, bistatic diagnostics and paired timing calculations. It does not regenerate matrices or attest to the host.

## Independent rerun

Use disposable directories on Linux. Set REPO to a local clone that contains both exact commits below, and P to the absolute path to the Python interpreter. Use the same preinstalled GHOST dependencies and pinned Linux libraries. A run here used Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, GCC 14.2.0, Xeon Platinum 8573C, four CPU quota and a 16 GiB memory cap. Allow 8 GiB of scratch. Logical CPUs 0–3 are used for affinity. Adjust these IDs as needed. Do not share a timing machine with other benchmark campaigns.

Start in an empty directory containing a disposable checkout of this evidence as `lab`. The two source snapshots may be obtained using the repository's read-only Git access. The prototype's SHA256SUMS refers to the contents of the separate G2D-0051 evidence tree.

```bash
set -euo pipefail
: "${P:?absolute Python path}" "${REPO:?Git repository containing both commits}"
export P PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0
mkdir pilot
git -C "$REPO" archive 70192d4c196c2fefe194e7c378101eab000f526c | tar -x -C pilot
(cd pilot && sha256sum --strict --quiet --check SHA256SUMS && bash build.sh)
mkdir pilot/main pilot/local
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C pilot/main
cd lab
"$P" -I -B verify.py
mv results archived-results
mkdir results
bash batch.sh 0 0
bash repeat.sh
bash checks.sh
"$P" -B power.py
for key in shield15 cards magnetic skew3750 reduced
do
  "$P" -B sample.py "$key"
done
"$P" -B summarize.py large reduced smooth timing
"$P" -I -B verify.py --regenerated
```

The generation scripts deliberately refuse to overwrite existing raw captures. Use new scratch directories for reruns. The commands serialize the phases for convenience. During the original measurement each timing lane started after its own diagnostic pair and could overlap the other lanes and control checks. Each timed pair used the same affinity. Launch and module import are part of cold wall. The solver timer excludes launch. The separate capture runs include writing vectors, which is why they are excluded from timing medians.

`pairs.py` alternates the first arm by lane and repetition. `large.py` uses the kit's standard fit, stock Automatic dispatch with the specified allowance and the same fixed validation stream for each arm. `controls.py` instead forces compression for the reduced comparisons and obtains an independent stock dense solve in a separate process. `sample.py` calls only the stock row oracle. The `reduced` command checks the four smaller versions with 32 sampled rows each per channel. The bistatic comparison in `power.py` uses the archived amplitude convention. No large arrays, binaries or local working directories are published. Cross-platform bitwise agreement is not assumed.

On the matched Linux environment, run `python3 -I -B crosscheck.py` from lab with the adjacent verified pilot directory. This optional check expects exact agreement with the previous 3,000-unknown case on the same runtime and hardware.
