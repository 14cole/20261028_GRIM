"""Fit measured polar samples with a spatial image, for cutting them by place.

The image is not the plotted one. It reaches so far beyond the area that the
samples support that it can reproduce any samples, also noise and targets
outside the plot. A place that only part of the samples supports costs more, so
whatever has a place in the supported area goes there. What is plotted makes no
difference: the samples tell a target outside an entered scene from one inside.
"""
import numpy as np
from matplotlib.path import Path
from scipy.fft import fft2, ifft2
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import LinearOperator, lsmr

from GRIM_Backend.plotting.requests import PlotCancelled
from .backprojection import _KERNEL_WIDTH, _FourierAxis
from .memory import resolve_memory_limit
from .support import C0, look_limits, supported_share

# Cells of the fit per resolution cell. Finer ones change no cut noticeably.
_CELLS_PER_RESOLUTION = 1.5
# A cell's weight is the fourth power of the part of the samples that support it,
# but at least this. If every cell outside the supported area had the least weight,
# large values inside would imitate a target just outside it. With a lower power or
# a larger least weight, targets share more with places that only few samples tell
# apart from theirs; a smaller least weight takes longer and imitates more.
# Where the coarse steps of a sweep can't tell a target from many places of the fit,
# all of them together may share as much as one, so each has a smaller least weight.
_LEAST_WEIGHT = 0.05
_FFT_WORKERS = -1


def fit_half_extents(azimuth_degrees, frequency_hz, elevation_degrees, valid):
    """``(half, alike)``: half extents (m) of the area that a fit of the samples holds, and how many of its places look alike.

    At each look, the samples repeat after certain distances, so nothing farther
    out is new. The step across is longest at the lowest frequency.
    """
    frequency, theta = np.asarray(frequency_hz, float), np.deg2rad(azimuth_degrees)
    supported, (across, along) = look_limits(azimuth_degrees, frequency, elevation_degrees, valid)
    sin, cos = abs(np.sin(theta)), abs(np.cos(theta))
    lowest = across * frequency.max() / frequency.min()
    half = np.array([np.max(lowest * cos + along * sin), np.max(lowest * sin + along * cos)])
    return half, across.max() / supported[0].min() * along.max() / supported[1].min()


class PolarFit(LinearOperator):
    """Samples of the image cells: sum c(x, y) exp(-j 4 pi f/c cos(el) (x sin a + y cos a)).

    ``matvec`` and ``rmatvec`` are a nonuniform FFT and its exact adjoint. The
    unknowns are the cells divided by their weights, the samples are divided by
    ``normalization``.
    """

    def __init__(self, azimuth_degrees, frequency_hz, elevation_degrees=0., *, valid=None, cancel=None):
        self.cancel = cancel
        azimuth, frequency = np.asarray(azimuth_degrees, float), np.asarray(frequency_hz, float)
        valid = np.ones((len(azimuth), len(frequency)), bool) if valid is None else np.asarray(valid, bool)
        looks, columns = np.nonzero(valid)
        if not len(looks):
            raise ValueError('Mask reconstruction requires finite native samples.')
        theta = np.deg2rad(azimuth)
        scale = 4 * np.pi / C0 * abs(np.cos(np.deg2rad(float(elevation_degrees))))
        half, alike = fit_half_extents(azimuth, frequency, elevation_degrees, valid)
        ends = scale * np.array([frequency.min(), frequency.max()])
        spans = np.array([np.ptp(np.outer(ends, part)) for part in (np.sin(theta), np.cos(theta))])
        cell = 2 * np.pi / spans / _CELLS_PER_RESOLUTION
        counts = np.ceil(half / cell).astype(int)
        self.grid_shape = tuple(int(2 * n + 1) for n in counts)
        needed = 700 * len(looks) + 260 * int(np.prod(self.grid_shape, dtype=np.int64)) + 16 * 1024**2
        if needed > resolve_memory_limit():
            raise ValueError(f'Mask reconstruction needs about {needed / 1024**3:.1f} GiB of memory, more than half of what '
                             'is free. Select fewer azimuths or frequencies.')
        self.x, self.y = (np.arange(-n, n + 1) * step for n, step in zip(counts, cell))
        self._check()
        axes = [_FourierAxis(self.x), _FourierAxis(self.y)]
        self.fft_shape = tuple(axis.size for axis in axes)
        self.pixels = np.ix_(*(axis.pixels for axis in axes))
        nonzero = _KERNEL_WIDTH**2
        cells = np.empty((len(looks), nonzero), np.int32 if np.prod(self.fft_shape) < 2**31 else np.int64)
        kernels = np.empty((len(looks), nonzero), np.float32)
        for start in range(0, len(looks), 16384):
            self._check()
            block = slice(start, start + 16384)
            wavenumber = scale * frequency[columns[block]]
            ix, wx = axes[0].stencil(wavenumber * np.sin(theta[looks[block]]))
            iy, wy = axes[1].stencil(wavenumber * np.cos(theta[looks[block]]))
            cells[block] = (ix[:, :, None] * self.fft_shape[1] + iy[:, None, :]).reshape(-1, nonzero)
            kernels[block] = (wx[:, :, None] * wy[:, None, :]).reshape(-1, nonzero)
        self.stencil = csr_matrix((kernels.ravel(), cells.ravel(), np.arange(len(looks) + 1) * nonzero),
                                  shape=(len(looks), int(np.prod(self.fft_shape, dtype=np.int64))))
        self.adjoint_stencil = self.stencil.T
        self._check()
        self.weights = np.maximum(supported_share(self.x, self.y, azimuth, frequency, elevation_degrees, valid)**4,
                                  _LEAST_WEIGHT / float(np.sqrt(alike)))
        self.scaled = (self.weights / axes[0].response[:, None] / axes[1].response).astype(np.float32)
        self.normalization = np.sqrt(len(looks))
        super().__init__(np.dtype(np.complex128), (len(looks), int(np.prod(self.grid_shape, dtype=np.int64))))

    def _check(self):
        if self.cancel is not None and self.cancel():
            raise PlotCancelled()

    def _matvec(self, value):
        self._check()
        padded = np.zeros(self.fft_shape, np.complex64)
        padded[self.pixels] = np.asarray(value).reshape(self.grid_shape) * self.scaled
        return self.stencil @ fft2(padded, workers=_FFT_WORKERS, overwrite_x=True).ravel() / self.normalization

    def _rmatvec(self, value):
        self._check()
        spectrum = self.adjoint_stencil @ np.asarray(value).ravel().astype(np.complex64)
        padded = ifft2(spectrum.reshape(self.fft_shape), norm='forward', workers=_FFT_WORKERS, overwrite_x=True)
        return (padded[self.pixels] * self.scaled).ravel() / self.normalization

    def solve(self, samples, *, tolerance=5e-4, maximum_steps=300):
        """Smallest image that reproduces ``samples``, with the solver's report."""
        solved = lsmr(self, np.asarray(samples) / self.normalization, atol=1e-8, btol=tolerance,
                      conlim=1e6, maxiter=maximum_steps)
        self._check()
        return solved

    def share_inside(self, vertices):
        """Part of each cell that lies inside the polygon ``vertices`` (m)."""
        vertices = np.asarray(vertices, float)
        polygon = Path(np.vstack((vertices, vertices[:1])))
        share = np.zeros(self.grid_shape)
        step = np.array([self.x[1] - self.x[0], self.y[1] - self.y[0]])
        first = np.array([self.x[0], self.y[0]])
        low = np.clip(np.floor((vertices.min(axis=0) - first) / step + .5).astype(int), 0, np.array(self.grid_shape) - 1)
        high = np.clip(np.floor((vertices.max(axis=0) - first) / step + .5).astype(int), 0, np.array(self.grid_shape) - 1)
        x, y = self.x[low[0]:high[0] + 1], self.y[low[1]:high[1] + 1]
        places = np.stack(np.meshgrid(x, y, indexing='ij'), axis=-1)
        self._check()
        inside = polygon.contains_points(places.reshape(-1, 2)).reshape(places.shape[:2]).astype(float)
        # Cells that an edge passes count by the part of an 8 by 8 raster that lies inside.
        edges = np.zeros(inside.shape, bool)
        for start, end in zip(vertices, np.roll(vertices, -1, axis=0)):
            count = int(np.ceil(np.max(abs(end - start) / step) * 4)) + 2
            passed = np.floor((np.linspace(start, end, count) - first) / step + .5).astype(int) - low
            for shift in np.stack(np.meshgrid((-1, 0, 1), (-1, 0, 1)), axis=-1).reshape(-1, 2):
                near = passed + shift
                near = near[np.all((near >= 0) & (near < inside.shape), axis=1)]
                edges[near[:, 0], near[:, 1]] = True
        offsets = (np.arange(8) - 3.5) / 8
        raster = np.stack(np.meshgrid(offsets, offsets, indexing='ij'), axis=-1).reshape(-1, 2) * step
        on_edge = places[edges]
        for start in range(0, len(on_edge), 4096):
            self._check()
            points = on_edge[start:start + 4096, None, :] + raster
            on_edge[start:start + 4096, 0] = polygon.contains_points(points.reshape(-1, 2)).reshape(len(points), -1).mean(axis=1)
        inside[edges] = on_edge[:, 0]
        share[low[0]:high[0] + 1, low[1]:high[1] + 1] = inside
        return share
