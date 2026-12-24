"""A crop typed as 90 to -90, the way older recipes and scripts can hold it. main keeps the front, UPD-010 the rear, and nothing says so."""
import contextlib
import io
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import crop_dataset
az = np.arange(-180., 181.)
level = np.where(np.abs(az) <= 90, 10., -30.)
grid = RcsGrid(az, [0.], [9.], ['VV'], rcs=(10 ** (level / 20)).reshape(-1, 1, 1, 1).astype(complex), units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
said = io.StringIO()
with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
    cut = crop_dataset(grid, azimuth_range=(90., -90.))
kept = np.asarray(cut.azimuths)
print(f'{len(kept)} looks, {int((np.abs(kept) < 90).sum())} of them within 90 deg of the nose, mean {10 * np.log10(np.nanmean(cut.power)):.2f} dBsm; '
      f'message: {said.getvalue().strip() or "none"}')
