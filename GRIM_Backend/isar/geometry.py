"""Physical selection and image-coordinate helpers shared by GUI and scripts."""
from __future__ import annotations

import numpy as np

from GRIM_Backend.datasets.periodic_azimuth import distinct_directions, unwrap
from .support import is_supported, missing_steps


def aperture_indices(indices, degrees, center=None):
    """Selected samples for one aperture, each look direction once.

    The aperture is continuous through the seam, so 0 and 360 would otherwise
    be two samples at one angle. The first stored sample is kept.
    """
    if center is None:
        return list(indices)
    stored = np.sort(np.asarray(indices, dtype=int))  # The body frame turns azimuth around.
    first = set(stored[distinct_directions(np.asarray(degrees, dtype=float)[stored], every_turn=True)].tolist())
    return [index for index in indices if index in first]


def aperture_bands(indices, degrees):
    """``angular_bands`` closed across the seam, with each band's center.

    Sectors ending at 360 (or 180) and starting at 0 (or -180) are one
    aperture. Its center selects the continuous angle branch; other bands need
    none and return ``None``, and so does a full circle.
    """
    bands = angular_bands(indices, degrees)
    looks = [look for band in bands for look in band]
    angles = np.asarray(degrees, dtype=float)
    if len(looks) < 2 or angles[looks[-1]] - angles[looks[0]] > 360. + 1e-6:
        return bands, [None] * len(bands)
    sectors = _sectors_of_a_turn(looks, angles)
    if sectors is None:
        return [looks], [None]
    # Only one sector can run through the seam. It comes last.
    sectors.sort(key=lambda sector: (angles[sector[0]] > angles[sector[-1]], angles[sector[0]]))
    centers, last = [None] * len(sectors), angles[sectors[-1]]
    if last[0] > last[-1]:
        centers[-1] = float(np.mean(unwrap(last, (last[0] + last[-1] + 360.) / 2)))
    return sectors, centers


def _sectors_of_a_turn(looks, angles):
    """The sectors of ``looks``, each in the order of its sweep, or None for a full circle.

    ``looks`` increase in angle, over one turn at most. Whether a step is a gap
    depends on the steps around it, also on those beyond the seam.
    """
    looks = np.asarray(aperture_indices(looks, angles, 0.))
    steps = np.diff(angles[looks], append=angles[looks[0]] + 360.)

    def starting_after(step, *rows):
        return [np.roll(row, -step - 1) for row in rows]

    # The widest step, at the seam if others are as wide, is where a sweep starts and ends.
    widest = len(steps) - 1 if steps[-1] >= steps.max() - 1e-6 else int(np.argmax(steps))
    looks, steps = starting_after(widest, looks, steps)
    largest = np.abs(angles[looks]).max()
    gaps = missing_steps(steps[:-1], largest)
    # In a full circle even that one is no gap beside the six steps on each side, and at most 90 degrees.
    around = missing_steps(steps[np.arange(-6, len(steps) + 6) % len(steps)], largest)[6:-6]
    if steps[-1] <= 90. and not around[-1]:
        if not around.any():
            return None
        looks, gaps = starting_after(int(np.flatnonzero(around)[-1]), looks, around)
        gaps = gaps[:-1]
    return [sector.tolist() for sector in np.split(looks, np.flatnonzero(gaps) + 1)]


def angular_bands(indices, degrees):
    """Group selected samples by angular support, preserving regular strides.

    A step is a gap if it is much larger than those around it, so neither a
    legitimate change in acquisition density nor a second pass between the
    looks of the first one is mistaken for many isolated samples.
    Singleton sectors are retained for callers to explain, never discarded.
    """
    ids = np.asarray(indices, dtype=np.int64)
    if not ids.size:
        return []
    angles = np.asarray(degrees, dtype=float)[ids]
    if not np.all(np.isfinite(angles)):
        raise ValueError("ISAR azimuth samples must be finite")
    order = np.argsort(angles, kind="stable")
    ids, angles = ids[order], angles[order]
    steps = np.diff(angles)
    if np.any(steps <= 0):
        raise ValueError("Selected ISAR azimuths must be distinct")
    cuts = np.flatnonzero(missing_steps(steps, np.abs(angles).max())) + 1
    return [part.tolist() for part in np.split(ids, cuts)]


def angular_sublooks(indices, degrees, *, maximum_span=10.0, overlap=0.75):
    """Cover each sector with overlapping looks of at most ``maximum_span`` degrees.

    The aperture taper fades every look to zero at its ends, so a short flash
    halfway between two looks that only touch would vanish from both. Each
    look starts on an acquired sample, at most ``1 - overlap`` of a width
    after the previous one, or at the next sample where sampling is coarser.

    A sector's first and last looks end at its own ends. A full circle has no
    ends: its looks continue through the seam and use each direction once. A
    look lists its samples in angle order, so one through the seam reads
    ..., 359, 0, 1, ...
    """
    if not np.isfinite(maximum_span) or maximum_span <= 0:
        raise ValueError("Sublook width must be finite and positive")
    if not np.isfinite(overlap) or not 0 <= overlap < 1:
        raise ValueError("Sublook overlap must be in [0, 1)")
    angles = np.asarray(degrees, dtype=float)
    looks, sectors = [], angular_bands(indices, angles)
    every, closed = [look for band in sectors for look in band], False
    if len(every) > 1 and angles[every[-1]] - angles[every[0]] <= 360. + 1e-6:
        sectors = _sectors_of_a_turn(every, angles)
        closed = sectors is None
        sectors = [aperture_indices(every, angles, 0.)] if closed else sectors
    for sector in map(np.asarray, sectors):
        values, count = angles[sector], len(sector)
        values = np.where(values < values[0], values + 360., values)
        if closed:
            sector, values = np.r_[sector, sector], np.r_[values, values + 360.]
        near = np.diff(values) <= maximum_span + 1e-10
        alone = np.flatnonzero(~(np.r_[near, False] | np.r_[closed and near[count - 1], near]))
        if alone.size:
            raise ValueError(
                f"Azimuth {values[alone[0]]:g}° has no second sample within the "
                f"{maximum_span:g}° sublook bound; select a denser angular sector"
            )
        stops = np.searchsorted(values, values + maximum_span + 1e-10, side="right")
        steps = np.searchsorted(values, values + maximum_span * (1.0 - overlap) + 1e-10, side="right") - 1
        steps = np.maximum(steps, np.arange(len(values)) + 1)
        # The last look of an open sector is the full-width one that ends it.
        last = count - 1 if closed else int(np.searchsorted(values, values[-1] - maximum_span - 1e-10))
        start = 0
        while start <= last:
            if stops[start] - start >= 2:
                looks.append(sector[start:stops[start]].tolist())
            start = int(steps[start]) if closed or start == last else min(int(steps[start]), last)
    return looks


def _body_axis_name(basis):
    """Name an image axis that lies on a body axis, with its azimuth direction.

    The direction is spelled out because Assembly CAD axes differ (+y is nose).
    """
    if basis is None:
        return None
    for name, axis in (("X → azimuth 0°", (1., 0.)), ("Y → azimuth 90°", (0., 1.)),
                       ("−X → azimuth 180°", (-1., 0.)), ("−Y → azimuth 270°", (0., -1.))):
        if np.allclose(np.asarray(basis, dtype=float)[:2], axis, rtol=0, atol=1e-9):
            return name
    return None


def image_axis_labels(band, unit_name, elevation_degrees=0.0, *, explicit_frame=False):
    """Label this panel's frame independently of other selected apertures."""
    contract = band.get("image_contract", {})
    body_xy = bool(contract.get("source_coordinate_convention"))
    # A sector keeps look labels; wide and composite images share the body frame.
    if body_xy and (band.get("composite") or np.ptp(band["az_values"]) > 180.0):
        body = [_body_axis_name(contract.get(key)) for key in ("cross_range_basis", "range_basis")]
        if all(body):
            return tuple(f"Body {name} ({unit_name})" for name in body)
    if band.get("composite"):
        return f"Cross-Range at 0° ({unit_name})", f"Down-Range at 0° ({unit_name})"
    frame = ""
    if explicit_frame or body_xy:
        center = contract.get("look_center_degrees")
        if center is None:
            center = float(np.mean(band["az_values"]))
        elif body_xy:
            # Name the acquired azimuth, not the internal processing angle.
            center = 270.0 - float(center)
            center += 360.0 * np.round((np.mean(band["az_values"]) - center) / 360.0)
        frame = f" at {round(float(center), 6):g}°"
    if abs(float(elevation_degrees)) > 1.0e-9:
        return f"Horizontal Cross-Range{frame} ({unit_name})", f"Horizontal Range{frame} ({unit_name})"
    return f"Cross-Range{frame} ({unit_name})", f"Range{frame} ({unit_name})"


def axis_edges(axis):
    """Outer edges of a regular center-coordinate axis, including descending axes."""
    values = np.asarray(axis, dtype=float)
    if values.ndim != 1 or values.size < 2 or not np.all(np.isfinite(values)):
        raise ValueError("Image axes need at least two finite centers")
    steps = np.diff(values)
    if steps[0] == 0 or not np.allclose(steps, steps[0], rtol=1e-7, atol=abs(steps[0]) * 1e-9):
        raise ValueError("Image display requires uniformly spaced centers")
    return float(values[0] - steps[0] / 2), float(values[-1] + steps[0] / 2)


def image_extent(band):
    """Full image boundary, retained even when magnitude is display-decimated."""
    return [*axis_edges(band["x_range"]), *axis_edges(band["y_range"])]


def shown_extent(band):
    """The part to show: all of an entered scene, otherwise what the samples support."""
    extent = image_extent(band)
    supported = band.get("supported_half_extent")
    if supported is None or band.get("accuracy_plan", {}).get("scene_extent_source") == "requested":
        return extent
    x, y = map(float, supported)
    return [max(extent[0], -x), min(extent[1], x), max(extent[2], -y), min(extent[3], y)]


def blank_unsupported(band, display):
    """Take out of ``display`` what the samples do not support, unless a scene was entered."""
    area = band.get("supported_area")
    if area is not None and band.get("accuracy_plan", {}).get("scene_extent_source") != "requested":
        x, y = (band[key] if edges is None else (edges[:-1] + edges[1:]) / 2 for key, edges in (
            ("x_range", band.get("display_x_edges")), ("y_range", band.get("display_y_edges"))))
        display[~is_supported(x, y, area["limits"], area["sector_degrees"])] = np.nan
    return display


def reduced_axis_edges(axis, max_side):
    """Actual edges of max-pooled cells, including a partial final block."""
    axis = np.asarray(axis, float)
    step = axis[1] - axis[0]
    stride = max(1, int(np.ceil(len(axis) / max_side)))
    return np.r_[axis[np.arange(0, len(axis), stride)] - step/2, axis[-1] + step/2]


def pool_image_peaks(image, row_stride, column_blocks, *, cancel=None, max_cells=262_144):
    """Exact block peaks and native indices using bounded row/column tiles."""
    image = np.asanyarray(image)
    rows = (image.shape[0] + row_stride - 1) // row_stride
    shape = (rows, len(column_blocks))
    values = np.full(shape, np.nan, dtype=image.dtype)
    row_indices = np.full(shape, -1, dtype=np.int32)
    column_indices = np.full(shape, -1, dtype=np.int32)
    for column, bounds in enumerate(column_blocks):
        if bounds is None:
            continue
        start, stop = bounds
        width = min(stop - start, max(1, int(max_cells) // row_stride))
        grouped_rows = max(1, int(max_cells) // (width * row_stride))
        height = grouped_rows * row_stride
        if row_stride <= max_cells:
            for first in range(0, image.shape[0], height):
                end = min(image.shape[0], first + height)
                count = (end - first + row_stride - 1) // row_stride
                for left in range(start, stop, width):
                    if cancel is not None:
                        cancel()
                    right = min(stop, left + width)
                    block = image[first:end, left:right]
                    scratch = np.full((count * row_stride, right - left), -np.inf, dtype=image.dtype)
                    valid = np.isfinite(np.ma.getdata(block)) & ~np.ma.getmaskarray(block)
                    np.copyto(scratch[:end-first], np.ma.getdata(block), where=valid)
                    flat = scratch.reshape(count, -1)
                    peak = np.argmax(flat, axis=1)
                    value = flat[np.arange(count), peak]
                    index = np.arange(first // row_stride, first // row_stride + count)
                    iy = index * row_stride + peak // (right - left)
                    ix = left + peak % (right - left)
                    old_y, old_x = row_indices[index, column], column_indices[index, column]
                    old = values[index, column]
                    before = (iy < old_y) | ((iy == old_y) & (ix < old_x))
                    replace = np.isfinite(value) & (~np.isfinite(old) | (value > old) | ((value == old) & before))
                    indices = index[replace]
                    values[indices, column] = value[replace]
                    row_indices[indices, column], column_indices[indices, column] = iy[replace], ix[replace]
            continue
        height = max(1, int(max_cells) // width)
        for first in range(0, image.shape[0], height):
            end = min(image.shape[0], first + height)
            for left in range(start, stop, width):
                if cancel is not None:
                    cancel()
                right = min(stop, left + width)
                block = image[first:end, left:right]
                valid = np.isfinite(np.ma.getdata(block)) & ~np.ma.getmaskarray(block)
                scratch = np.where(valid, np.ma.getdata(block), -np.inf)
                for row in range(first // row_stride, (end - 1) // row_stride + 1):
                    top, bottom = max(first, row * row_stride), min(end, (row + 1) * row_stride)
                    tile = scratch[top - first:bottom - first]
                    position = int(np.argmax(tile))
                    value = tile.flat[position]
                    if not np.isfinite(value):
                        continue
                    iy, ix = top + position // (right - left), left + position % (right - left)
                    old_y, old_x = row_indices[row, column], column_indices[row, column]
                    if (not np.isfinite(values[row, column]) or value > values[row, column]
                            or (value == values[row, column] and (iy, ix) < (old_y, old_x))):
                        values[row, column] = value
                        row_indices[row, column], column_indices[row, column] = iy, ix
    return values, row_indices, column_indices


def attach_block_peak_probe(artist, x_edges, y_edges, x_axis, y_axis, x_indices, y_indices):
    """Attach bounded overview probes without retaining full numerical pixels."""
    x_edges, y_edges = np.asarray(x_edges), np.asarray(y_edges)
    x_axis, y_axis = np.asarray(x_axis), np.asarray(y_axis)
    x_indices, y_indices = np.asarray(x_indices), np.asarray(y_indices)

    def cell(edges, value):
        if value is None:
            return None
        sign = 1 if edges[-1] > edges[0] else -1
        ordered, coordinate = edges * sign, value * sign
        if not np.isfinite(coordinate) or coordinate < ordered[0] or coordinate > ordered[-1]:
            return None
        return min(len(edges) - 2, int(np.searchsorted(ordered, coordinate, side="right")) - 1)

    def probe(x, y):
        column, row = cell(x_edges, x), cell(y_edges, y)
        if column is None or row is None:
            return None
        ix, iy = int(x_indices[row, column]), int(y_indices[row, column])
        if ix < 0 or iy < 0:
            return None
        values = np.ma.asarray(artist.get_array()).reshape(x_indices.shape)
        value = values[row, column]
        if np.ma.is_masked(value) or not np.isfinite(value):
            return None
        return float(x_axis[ix]), float(y_axis[iy]), float(value)

    artist._grim_native_probe = probe
    artist._grim_display_reduced = True


def draw_image(ax, band, display, **options):
    """Use a mesh only when display pooling leaves unequal cell widths."""
    x, y = band.get('display_x_edges'), band.get('display_y_edges')
    if x is not None and y is not None and not all(
        np.allclose(np.diff(edges), np.diff(edges)[0], rtol=1e-7, atol=0) for edges in (x, y)
    ):
        return ax.pcolormesh(x, y, display.T, shading='flat', rasterized=True, **options)
    return ax.imshow(display.T, extent=image_extent(band), origin='lower',
                     aspect='auto', interpolation='nearest', **options)
