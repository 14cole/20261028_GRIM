# Q12 · Saving and interrupted builds

Tested at 86a884201a89e25cbbef3b55376a9099884b41f6 on Linux. Run `python panels.py`, `python builds.py`, `python saves.py` and `python looks.py` here with the repository requirements. The scripts use the Part 1 fixed-file writer and disposable directories. Process-stop cases use fork on Linux. Injected errors never fill the disk.

The synthetic fields are constant on the grid. At 1 GHz, elevation 0°, azimuth 0°, 90°, 180°, 270°, both VV and HH, every look is 0 dB down. The scripts verify that each output has equal power at all eight looks. With amplitudes 1 + 1, A yields 4 m² total and 1 m² parts. With 2 + 4, B yields 36 and 16. Each numeric discrepancy below affects eight of eight looks. These are software tests. No electromagnetic approximation or reference refinement is involved.

## 1. A result can pass the freshness check with the wrong recipe

In `builds.py` the scheduling hook calls the real `run_recipe`. The first interleaving allows A to save between B's initial save and the read in `Vehicle.build` (headless.py, lines 318–321). B reports success, saves its own recipe, and the reader returns current with zero warnings. The output holds A's 4 m². Immediately replaying the saved B yields 36 m², a −9.54 dB discrepancy. The uninterrupted control gives 36 twice.

The second interleaving replaces the B part with amplitude 1 after publication, before the final recipe save. Again the reader returns current without warning. The 36 m² result exceeds the replay's 9 m² by 6.02 dB. Moving the identical replacement until after the final save correctly invalidates the result and gives a warning. The manifest fingerprints whatever is there at save time. It cannot prove those were the inputs of the finished job.

Bind the final recipe to the exact inputs read by the job. Check the recipe's revision as well as source identities before publication, then fail if they differ. This would reject both inconsistent results. A private plan and full checksums cost memory and reads, and a concurrent update can force a retry.

## 2. A second Save silently discards the first edit

Two live offscreen Assembly panels load A. P changes the body file to B's and triggers the actual Save action. With A's part still present, the result is 9 m². Q changes only shadowing and saves. It sees no file change. The body reverts to A's, giving 4 m², −3.52 dB. Both saves report success. Reloading Q before the edit preserves 9 m². Shadowing cannot explain the difference for this fixed part.

There is also a rollback variant. In `saves.py`, allow an independent save with body aa to complete immediately before an earlier writer's JSON replacement fails. The test verifies aa reached disk. The failing writer then restores the original A over aa without a source warning. See `as_before_on_failure` in recipe.py, lines 605–621. Use an expected revision under a short shared writer lock. Only undo writes still owned by that transaction. This preserves the newer edit but may reject a stale save and requires a locking strategy that works across the actual clients.

## 3. Errors and process stops have different consequences

- One simulated space failure immediately before any of the first five build publication operations restores A. At the sixth, the final JSON rename, the call raises and restores recipe A but leaves both B outputs. The total is 9.54 dB above A and the reader correctly says stale. The previous result is gone from its normal location. Repeated failures also obstruct restoration of renamed files. A backup remains in those tests.
- Stopping the process after the first output link leaves the A total with B parts. The reader says stale. Stopping just after either backup rename can leave the normal file name absent. Backups in the table count retained files, without assuming automatic recovery.
- Save copies placement files directly before replacing the JSON. Stopping after the first copy leaves A's recipe, B's points and A's lines. The reader warns. One-shot errors including a partial copy recover. Simulating continued lack of space during restoration leaves an empty points file and the initial exception. The placement tests exercise storage with minimal sidecars, without solving them.

Stage sidecars under a generation identifier, keep the previous generation until commit and use one atomic manifest switch or a recovery journal for the fixed names. This would avoid the mixed sets. It needs temporary space for both generations, stale-file cleanup and care for consumers opening the fixed names directly.

The real read-only folder and simulated refusal of hard links both failed with A preserved. A nested 381-character path worked. A single very long component failed cleanly as a derived filename exceeded the local limit. Lengths depend on the temporary directory. No native Windows, real syncing or network drive, literal disk exhaustion, power loss, or enumeration of every byte write was tested. The stop tests cover named publication boundaries.
