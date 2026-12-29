# Item 8, independent smooth-shape fixtures

Commit before computation. These synthetic reference cases use analytic
contours and no GHOST imports. The ogive is unrelated to the Woo measurements.

* Rotating a circular arc of radius 125 mm centered at (rho,z) = (-75,0) mm
  gives a spindle of length 200 mm and radius 50 mm. Use k = 24 1/m,
  epsilon = 3 - 0.05i, mu = 1. Incident along -z. Use the full-wave ring
  source method from round/reference.py with exact meridian tangents.
  Require final field change below 0.25% of amplitude, boundary fit residual
  below 2%, and sphere control within 0.05% of complex Mie amplitude.
* Centered perfectly conducting ellipse with semiaxes 120 mm and 80 mm,
  k = 30 1/m. Monostatic angles from +x toward +y, 0 through 180 in
  5-degree steps. Require the final complex-field step and circle-control
  error below 1e-6 of peak in both channels and independent-grid boundary
  residual below 1e-5 of peak incident boundary data.
* The fixture checker rejects a complex error over 1% of peak or a level
  error over 0.25 dB. Inject a common 2% amplitude scale fault, a sign
  change and a polarization swap for nonidentical channels.
