"""The part of the scene that the acquired azimuth and frequency steps support.

At a look ``psi`` away from the center of the sector, a point at cross-range
``x`` and range ``y`` lies at ``x cos psi - y sin psi`` across the line of
sight and ``x sin psi + y cos psi`` along it. The azimuth step limits the first
distance, the frequency step the second one. A point is supported if every look
keeps it within both limits. In a narrow sector that is a rectangle. In a wide
one its corners are missing, and its sides may lie closer.
"""
import numpy as np

C0 = 299_792_458.0
# A missing block of samples may have zero weight, but it must never be
# interpolated into apparently observed samples. A step over 2.5 times the robust
# local one means that at least two samples are missing, and still allows for
# steps that are merely uneven.
GAP_FACTOR = 2.5


def spacing_summary(differences: np.ndarray) -> tuple[float, float, float]:
    """Return robust nominal step, relative spread, and large-gap threshold."""

    positive = np.asarray(differences, dtype=float)
    positive = positive[np.isfinite(positive) & (positive > 0.0)]
    if positive.size == 0:
        return 0.0, 0.0, 0.0
    median = float(np.median(positive))
    spread = (
        float(np.max(positive) - np.min(positive)) / median
        if positive.size > 1 and median > 0.0
        else 0.0
    )
    # A single missing sector pushes the ordinary median toward the gap when
    # only three or four samples are selected.  Estimate the acquired cadence
    # from the lower half of the spacings instead.
    ordered = np.sort(positive)
    lower_count = max(1, (ordered.size + 1) // 2)
    nominal = float(np.median(ordered[:lower_count]))
    return nominal, spread, GAP_FACTOR * nominal


def sampling_limits(azimuth_degrees, frequency_hz, elevation_deg=0.0) -> tuple[float, float]:
    """Distances (m) across and along the line of sight that one look supports.

    A point farther out aliases at least at the highest frequencies: it reads
    too low at its own place and appears again on the other side. Resampling
    onto a finer grid does not change that, so the acquired steps count here.
    Missing sectors and bands do not.
    """

    def step(values):
        gaps = np.diff(np.unique(np.asarray(values, dtype=float)))
        _nominal, _spread, gap_limit = spacing_summary(gaps)
        return float(np.mean(gaps[gaps <= gap_limit]))

    scale = C0 / (4.0 * abs(float(np.cos(np.deg2rad(elevation_deg)))))
    return (scale / (float(np.max(frequency_hz)) * np.deg2rad(step(azimuth_degrees))),
            scale / step(frequency_hz))


def supported_outline(limits, sector_degrees) -> np.ndarray:
    """Outline of the supported area from (x, 0) to (0, y); the other quarters mirror it."""
    half = np.deg2rad(min(float(sector_degrees) / 2.0, 90.0))
    angle = np.linspace(0.0, np.pi / 2.0, 361)
    # Largest part of the distance that any look of the sector sees across and along.
    across = np.cos(np.maximum(angle - half, 0.0))
    along = np.sin(np.minimum(angle + half, np.pi / 2.0))
    with np.errstate(divide="ignore"):
        distance = np.minimum(limits[0] / across, limits[1] / along)
    return distance[:, None] * np.column_stack((np.cos(angle), np.sin(angle)))


def supported_half_extents(azimuth_degrees, frequency_hz, elevation_deg=0.0) -> tuple[float, float]:
    """Largest cross-range and range (m) of the area that the samples support."""
    outline = supported_outline(sampling_limits(azimuth_degrees, frequency_hz, elevation_deg),
                                np.ptp(np.asarray(azimuth_degrees, dtype=float)))
    return tuple(float(value) for value in outline.max(axis=0))


def is_supported(x, y, limits, sector_degrees) -> np.ndarray:
    """Which places of the grid ``x`` by ``y`` lie inside the outline."""
    outline = supported_outline(limits, sector_degrees) * (1.0 + 1e-9)
    highest = np.interp(np.abs(x), outline[::-1, 0], outline[::-1, 1], right=-np.inf)
    return np.abs(np.asarray(y))[None, :] <= highest[:, None]


def supported_share(x, y, azimuth_degrees, frequency_hz, elevation_deg=0.0) -> np.ndarray:
    """Part of the samples whose steps support each place of the grid ``x`` by ``y``.

    It is 1 inside the outline. Farther out, the lower frequencies still support
    a place that the highest one doubles, and some looks one that others don't.
    """
    limits = sampling_limits(azimuth_degrees, frequency_hz, elevation_deg)
    looks = np.deg2rad(np.asarray(azimuth_degrees, dtype=float))
    looks = looks[np.linspace(0, len(looks) - 1, min(len(looks), 41)).astype(int)]
    low, high = float(np.min(frequency_hz)), float(np.max(frequency_hz))
    x, y = np.asarray(x, np.float32)[:, None], np.asarray(y, np.float32)[None, :]
    share = np.zeros((x.size, y.size), np.float32)
    for sin, cos in zip(np.sin(looks).astype(np.float32), np.cos(looks).astype(np.float32)):
        across = np.maximum(np.abs(x * cos - y * sin), np.float32(1e-6 * limits[0]))
        band = np.clip((np.float32(high * limits[0]) / across - np.float32(low)) / np.float32(high - low), 0.0, 1.0)
        share += band * (np.abs(x * sin + y * cos) <= limits[1])
    return share / len(looks)


def supported_area(limits, sector_degrees, unit_scale=1.0) -> dict:
    """What an image has to know about its supported area, in its own unit of length."""
    limits = [float(limit) * unit_scale for limit in limits]
    return {"supported_half_extent": supported_outline(limits, sector_degrees).max(axis=0).tolist(),
            "supported_area": {"limits": limits, "sector_degrees": float(sector_degrees)}}


def gap_summary(values) -> tuple[int, float, float]:
    """Number of missing stretches, the largest one, and their part of the whole axis."""
    steps = np.diff(np.unique(np.asarray(values, dtype=float)))
    nominal, _spread, limit = spacing_summary(steps)
    gaps = steps[steps > limit]
    return len(gaps), float(gaps.max(initial=0.0)), float(np.sum(gaps - nominal) / max(np.sum(steps), 1e-300))
