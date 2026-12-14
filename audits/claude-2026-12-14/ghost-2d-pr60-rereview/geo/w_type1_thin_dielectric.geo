Title: TYPE 1 thin dielectric strip

# Coordinate units: meters. Start with 2D at 1 GHz.
# Illustrative input example; use mesh convergence for production results.
# The TYPE 1 line is the midsurface. Layer thickness uses the coordinate unit (meters here).

Segment: thin_strip 1
properties: 1 80 10 0 0
-0.02619069921472948 -0.04285928474987478 0.01759141301610975 0.0470469255395496

IBCS_Resistances:
10 thin_dielectric 0.0005 2

Dielectrics:
2 3.0 -0.02 1.0 0.0
