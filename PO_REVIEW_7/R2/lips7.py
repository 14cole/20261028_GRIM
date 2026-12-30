"""New tests. Dimensions in mm, angles in degrees."""
import numpy as np
AZ=np.arange(0.,360.,5.)
# x reaches, width, lip top, thickness, step, GHz, elevation, taper, split
EXTRA={
 'foil':(600,1900,130,52,.150,7.40,2.8,37.,0.,0),
 'control':(600,1900,130,52,.165,7.40,2.8,37.,0.,0),
 'H':(240,1390,190,91,.075,8.5,2.34,28.,0.,1),
 'J':(1040,1350,177,128,.12,3.0,6.90,33.,.18,0),
 'K':(180,1040,114,110,.05,2.2,9.37,61.,-.14,1),
 'L':(685,1610,220,124,.13,14.4,1.42,24.,.09,1),
}
