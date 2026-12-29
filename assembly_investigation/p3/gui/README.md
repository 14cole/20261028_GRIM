# Q11 | Window and script

Tested commit `86a884201a89e25cbbef3b55376a9099884b41f6` with the pinned dependencies on Linux, Qt offscreen. Run `python test_window.py` and `python stale.py` in this directory. Both use temporary copies of the Assembly example. These tests check software consistency only.

## A save can mark a stale result current

1. Build the example body by itself. Use uncompressed arrays in the GRIM file so changes to values do not affect its size. Open that saved vehicle in the real Assembly panel.
2. While the panel is open, replace the body with one with twice its coherent amplitudes. Keep byte count and modification time unchanged. A timestamp-preserving sync or restore could do this. The script emulates those conditions locally.
3. At this point an independent read of the saved vehicle correctly reports the result as stale. In the open window choose File → Save. Reading the saved vehicle again now reports the result as current. The old answer has not changed.
4. Rebuild that recipe with `headless.run_recipe`. At 0° azimuth, 0° elevation, 2 GHz VV the old answer was 8.962 dBsm at the cut peak and the rebuilt one 14.982 dBsm. All 6,480 samples are 6.021 dB low, 0% within 3 dB. The factor of two is injected to expose this bookkeeping fault. It predicts exactly the observed shift, and the script checks the complex fields. Changing the timestamp by one second instead keeps the result marked stale. See [data](stale.csv) and [plot](stale.png).

The live check in `panel._file_stamps` uses size and modification time for response files. The save path in `vehicle_file._save_to` trusts `_result_files()`, so a fresh manifest can tie an old result to a new input. Compare content digests with those at build before renewing the current status or including a result with a copy. Reuse the manifest read when possible. A full check can cost a sequential read of every input, especially expensive on network shares. Detecting the mismatch and rebuilding avoids the full 6.021 dB here. Until then, reopen before saving after a restore and rebuild when in doubt.

## Random edits

`test_window.py` shows AssemblyWorkspace and FeatureAssemblyPanel. It feeds file drops through Qt events, clicks Build, edits table and placement check states, requests folder changes, toggles mirrors and slant, rewrites and drops a points file, removes and replaces parts, saves and reopens. It accepts expected dialogs programmatically and calls some panel methods directly. It waits for builds to finish. This is not an operating system drag test or a test of the entire GRIM shell.

The [log](builds.csv) records each 15-action batch. The seeds reproduce choices within each action. The script compares each build's whole and parts complex arrays and axes with a headless run of the identical saved recipe. Each output has 360 azimuths, 0°, 15° and 30° elevation, 2 and 3 GHz, VV, HH and VH. This comparison shares the production solver and does not assess its accuracy. Metadata and file bytes are excluded.

Three 90-action sequences produced 18 builds. All 233,280 complex samples across both outputs matched exactly. All nonzero comparisons were within 3 dB. Equal zeros have no finite dB error.
