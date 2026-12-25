# UPD-068: automatic number of bounces, and rays to see them

The PO solver followed up to six bounces. Now it follows a ray until it leaves the body, up to 50 bounces. A smaller number can be chosen under Advanced, and the 3-D view draws the rays with a color for each bounce. Reviewed up to commit `963b0d22`.

**State: right.**

| Script | What it does | Result |
|---|---|---|
| `all_bounces.py CHECKOUT same OLD_CHECKOUT` | Six bodies, bare and coated, against the version before | With six bounces every field is the same to the last digit, and so is automatic where no ray bounces more often |
| `all_bounces.py CHECKOUT ducts` | Two rectangular ducts against my own full-wave solver | All bounces come closer than one. Average over 0 to 70 degrees off the axis, VV/HH/VH: square duct of 1.5 x 1.5 wavelengths -5.2/-2.5/-0.1 dB, flat duct of 2.0 x 1.2 wavelengths +1.2/+2.0/+1.4 dB |
| `all_bounces.py CHECKOUT rays` | The rays of the view against rays that I follow myself, 14 cases | They bounce at the same places and as often |
| `all_bounces.py CHECKOUT left` | What a chosen number is said to leave out | Within 0.3 % of the lit part |
| `rays_window.py CHECKOUT` (start it with `../UPD-024_to_028/run.sh CHECKOUT ../UPD-068/rays_window.py`) | The rays in the window: quick changes, other meshes, inches, a run meanwhile, closing GRIM | All right. The window stands still for 0.3 s at most |
| `on_windows.py` | The same on Windows, and the tests | All right |

## Good to know

Narrow ducts are the solver's weak place. Within 30 degrees of the axis of the flat duct it was 3 to 10 dB too high, and 30 to 50 degrees off the axis of the square one up to 9 dB too low. The guide (`GRIM_Backend/docs/PO_SOLVER.md`) says so now.
