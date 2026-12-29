# Item 12. Preregistered BoR capacity experiment

No large stress solves. For the 16 GiB scenario reserve 4 GiB for the OS and
other processes, leaving 12 GiB for solver admission. Forecast certified
monostatic cylinder solves at one frequency, 361 directions from 0 to 180
degrees, one worker. Radius equals half-height. PEC, epsilon 4 - 0.1i, and
the same material over a metal core at 90% scale. Sample diameters in air
wavelengths from 0.5 to 128, with finer spacing near transitions. Use no
disk spill. Separate dense streaming and compressed forecasts where possible.

Actual solve in a fresh process, one CPU, 3 GiB solver guard and 3 GiB
address-space cap, one frequency, certified 64-chord PEC sphere ka = 6,
radius 50 mm, same angles, both channels. Save the complex fields. Compare
unaltered settings with smaller streamed tiles, angle cache and near
integration batches in cases.py. Also test individual changes if resources
allow. No accuracy tolerance or precision changes. A backup smaller
48-chord case is allowed if either main run cannot complete under the cap.

Reference is the metal sphere Bessel series in cases.py, orders 20 and 32
to 1e-10 relative, with a Rayleigh-limit check. Require all answers within
0.25 dB and 2 percent of exact peak complex field, prototype within 1e-6 of
stock peak. Inject a 5% gain fault. Report the measured RSS reduction even
if below the target of 20%. No speed comparison.
