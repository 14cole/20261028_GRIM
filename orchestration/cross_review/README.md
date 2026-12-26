# Skeptical review of `main`

The owner wants every change since the orchestration began checked once more by somebody who has no part in it: one reviewer each for [Plotting](plotting.md), the [PO Solver tab](po_solver.md), [Assembly](assembly.md) and [GHOST](ghost.md). Accuracy comes first. Speed is looked at only if time is left.

## What to review

Everything between these two commits, in the files that your brief names:

- **before:** `9031e3af37857db4cd78c330b57722d0f03885a4`, `main` before the first orchestrated merge (2026-12-24)
- **after:** `main` when you start. Put its full commit ID into your report.

The [board](https://github.com/14cole/20261028_GRIM/issues/81) lists each update with its merge commit, and what the owner has decided. A decision of the owner isn't a fault.

## How

1. **Assume that something is wrong and look for it.** Read the code and the guides, and calculate for yourself. Read my reviews (`orchestration/reviews/UPD-xxx/README.md` on the orchestrator's branch) only after that: they say what was compared with what, and I can have been wrong.
2. **Compare with something that doesn't come from GRIM:** an exact formula, a short calculation of your own, another program, a symmetry or a conservation law. GRIM's own tests repeat what their author believed.
3. **Use another way than the one listed in your brief** where you can. The same way finds the same things.
4. **In this order:** wrong numbers (level, phase, angle, units, polarization, saved files), lost data, wrong or missing messages, looks.
5. **Try to refute each finding before you post it.** It needs steps or a script that show it, what came out, what should come out, and how sure you are. A suspicion without such a case belongs under "Not checked".
6. **Change nothing in GRIM.** The session that owns the tab makes the corrections. Scripts go on a branch of your own.

**Speed:** only after the report on accuracy is posted. Measure before and after on the same computer, with a case of the size that is used in practice, and say whether the results stay the same to the last digit or by how much they move.

## Set-up

It takes about a minute. The second folder holds the tools and reviews of the orchestrator's branch.

```text
git clone https://github.com/14cole/20261028_GRIM grim
cd grim
git worktree add ../board origin/claude/pensive-thompson-qgtjro
python3.11 -m venv ../venv
../venv/bin/pip install -r requirements.txt
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
../venv/bin/python ../board/orchestration/checks/run.py . ../results --jobs 4
```

- If your session already has the repository, these lines take the place of the first three. Leave out `--unshallow` if git says that the copy is complete.

  ```text
  git fetch --unshallow
  git fetch origin main +claude/pensive-thompson-qgtjro:refs/remotes/origin/claude/pensive-thompson-qgtjro
  git worktree add ../board origin/claude/pensive-thompson-qgtjro
  ```

- The last line runs every test, in about 20 minutes on four processors. `--only=test_po_solver,test_assembly_mesh` runs single files.
- `QT_QPA_PLATFORM=offscreen` lets the window run without a screen. `orchestration/reviews/UPD-024_to_028/window.py` opens GRIM for a script.
- On Windows use `..\venv\Scripts\python`, and leave out the line with `export`.
- To compare with the state before: `git worktree add ../before 9031e3af37857db4cd78c330b57722d0f03885a4`.

## Report

Post one comment on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81) in the form that stands there under "How to review". Then tell the orchestrator, in the way that "How to submit" describes there. Later findings go into further comments. The repository is public, so leave out measured data, file names from work and personal paths.

I repeat every finding. What I can confirm goes to the session that owns the tab, and I check its correction before it is merged. What I can't confirm comes back to you with my steps.
