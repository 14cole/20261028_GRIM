"""Minimal non-GUI control. Exports with radius bounds -20 to +10 dB.
Expected 0° peak stays visible even when neighbours go off scale.
"""
import logging,tempfile
import numpy as np
from PIL import Image
from pathlib import Path
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.plot_data import build_azimuth_specs
from GRIM_Backend.reports.report import plan_azimuth_slides,export_report_images
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
for side in [-19,-21]:
    power=10**(np.array([side,0,side])[:,None,None,None]/10)
    grid=RcsGrid([-5,0,5],[0],[8],['VV'],rcs_power=power)
    specs=build_azimuth_specs([('Peak',grid)],kind='azimuth_polar',elevation=0,
             polarization='VV',frequencies=[8],y_limits=(-20,10),show_legend=False)
    print('series',specs[0].series[0].y)
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'pics'
        export_report_images(plan_azimuth_slides(specs),path,dpi=300)
        im=Image.open(next(path.rglob('*.png'))).convert('RGB')
        rgb=np.asarray(im).astype(int)
        print('trace pixels',np.count_nonzero(np.max(abs(rgb-[31,95,153]),axis=2)<30))
