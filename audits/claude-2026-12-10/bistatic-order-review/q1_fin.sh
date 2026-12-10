#!/bin/bash
# F2 fin: baseline P1 references, released P1/P2/P3 at 20 ppw, certified monostatic diagonal.
S=/tmp/claude-0/-home-user-20261028-GRIM/34683ac5-6634-5a70-a1b4-b7dff37e1b80/scratchpad
R() { python run.py "$@" | cut -c1-420; }
R $S/base47 geo/f2_fin.geo 6,8,10 survey results/fin_base_p1_020 basis_order=1 panels_per_wavelength=20
R $S/m42    geo/f2_fin.geo 6,8,10 survey results/fin_p1_020 basis_order=1 panels_per_wavelength=20
R $S/m42    geo/f2_fin.geo 6,8,10 survey results/fin_p2_020 basis_order=2 panels_per_wavelength=20
R $S/m42    geo/f2_fin.geo 6,8,10 survey results/fin_p3_020 basis_order=3 panels_per_wavelength=20
R $S/m42    geo/f2_fin.geo 6,8,10 survey results/fin_p2_geoN basis_order=2
R $S/m42    geo/f2_fin.geo 6,8,10 mono_auto results/fin_mono_auto
R $S/base47 geo/f2_fin.geo 6,8,10 survey results/fin_base_p1_080 basis_order=1 panels_per_wavelength=80
R $S/base47 geo/f2_fin.geo 6,8,10 survey results/fin_base_p1_160 basis_order=1 panels_per_wavelength=160
